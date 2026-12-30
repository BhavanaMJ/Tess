-- Additive migration. Existing domain data and authentication remain untouched.
CREATE SCHEMA tess_sync_private;
REVOKE ALL ON SCHEMA tess_sync_private FROM PUBLIC, anon, authenticated;
GRANT USAGE ON SCHEMA tess_sync_private TO authenticated;

CREATE TABLE tess_sync_private.records (
    owner_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    module text NOT NULL CHECK (module IN ('piggy','attire','orna')),
    collection text NOT NULL CHECK (collection ~ '^[a-z][a-z0-9_]{0,63}$'),
    record_id text NOT NULL CHECK (length(record_id) BETWEEN 1 AND 160),
    revision bigint NOT NULL CHECK (revision > 0),
    deleted boolean NOT NULL,
    payload jsonb NOT NULL CHECK (jsonb_typeof(payload) = 'object' AND octet_length(payload::text) <= 65536),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (owner_id,module,collection,record_id),
    UNIQUE (owner_id,module,revision)
);
CREATE TABLE tess_sync_private.operations (
    owner_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    module text NOT NULL,
    operation_id uuid NOT NULL,
    request jsonb NOT NULL,
    response jsonb NOT NULL,
    PRIMARY KEY (owner_id,module,operation_id)
);
ALTER TABLE tess_sync_private.records ENABLE ROW LEVEL SECURITY;
ALTER TABLE tess_sync_private.operations ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON ALL TABLES IN SCHEMA tess_sync_private FROM PUBLIC, anon, authenticated;

-- Definer only for private tables; no caller-provided owner, no dynamic SQL.
CREATE FUNCTION tess_sync_private.push(
    p_module text,p_collection text,p_record_id text,p_operation_id uuid,
    p_expected_revision bigint,p_payload jsonb,p_deleted boolean
) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path = '' AS $$
DECLARE
    uid uuid := auth.uid();
    request_doc jsonb;
    old_op tess_sync_private.operations%ROWTYPE;
    current_record tess_sync_private.records%ROWTYPE;
    next_revision bigint;
    result_doc jsonb;
BEGIN
    IF uid IS NULL OR coalesce((auth.jwt()->>'is_anonymous')::boolean,false) THEN
        RAISE EXCEPTION 'Authentication required' USING ERRCODE='42501';
    END IF;
    IF p_module IS NULL OR p_module NOT IN ('piggy','attire','orna')
      OR p_collection IS NULL OR p_collection !~ '^[a-z][a-z0-9_]{0,63}$'
      OR p_record_id IS NULL OR length(p_record_id) NOT BETWEEN 1 AND 160
      OR p_operation_id IS NULL OR p_expected_revision IS NULL OR p_expected_revision < 0
      OR p_payload IS NULL OR jsonb_typeof(p_payload) <> 'object'
      OR octet_length(p_payload::text) > 65536 OR p_deleted IS NULL
      OR (p_deleted AND p_payload <> '{}'::jsonb) THEN
        RAISE EXCEPTION 'Invalid change' USING ERRCODE='22023';
    END IF;
    request_doc := jsonb_build_object('collection',p_collection,'record_id',p_record_id,
        'expected_revision',p_expected_revision,'payload',p_payload,'deleted',p_deleted);
    -- Serializes per user/module so pull cursors cannot miss late commits.
    PERFORM pg_advisory_xact_lock(hashtextextended(uid::text || ':' || p_module,0));
    SELECT * INTO old_op FROM tess_sync_private.operations
      WHERE owner_id=uid AND module=p_module AND operation_id=p_operation_id;
    IF FOUND THEN
        IF old_op.request <> request_doc THEN
            RAISE EXCEPTION 'Operation ID reused with different content' USING ERRCODE='22023';
        END IF;
        RETURN old_op.response;
    END IF;
    SELECT * INTO current_record FROM tess_sync_private.records
      WHERE owner_id=uid AND module=p_module AND collection=p_collection AND record_id=p_record_id;
    IF coalesce(current_record.revision,0) <> p_expected_revision THEN
        RETURN jsonb_build_object('status','conflict','record',
            CASE WHEN current_record.revision IS NULL THEN NULL
                ELSE to_jsonb(current_record)-'owner_id' END);
    END IF;
    SELECT coalesce(max(revision),0)+1 INTO next_revision
      FROM tess_sync_private.records WHERE owner_id=uid AND module=p_module;
    INSERT INTO tess_sync_private.records
      (owner_id,module,collection,record_id,revision,deleted,payload)
      VALUES(uid,p_module,p_collection,p_record_id,next_revision,p_deleted,p_payload)
      ON CONFLICT(owner_id,module,collection,record_id)
      DO UPDATE SET revision=excluded.revision, deleted=excluded.deleted,
        payload=excluded.payload,updated_at=now()
      RETURNING * INTO current_record;
    result_doc := jsonb_build_object('status','accepted','record',to_jsonb(current_record)-'owner_id');
    INSERT INTO tess_sync_private.operations VALUES(uid,p_module,p_operation_id,request_doc,result_doc);
    RETURN result_doc;
END;
$$;

CREATE FUNCTION tess_sync_private.pull(p_module text,p_after bigint,p_limit integer)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path = '' AS $$
DECLARE uid uuid := auth.uid(); result_doc jsonb;
BEGIN
    IF uid IS NULL OR coalesce((auth.jwt()->>'is_anonymous')::boolean,false) THEN
        RAISE EXCEPTION 'Authentication required' USING ERRCODE='42501';
    END IF;
    IF p_module IS NULL OR p_module NOT IN ('piggy','attire','orna')
       OR p_after IS NULL OR p_after < 0 OR p_limit IS NULL OR p_limit NOT BETWEEN 1 AND 200 THEN
        RAISE EXCEPTION 'Invalid pull parameters' USING ERRCODE='22023';
    END IF;
    SELECT jsonb_build_object('records',coalesce(jsonb_agg(to_jsonb(r)-'owner_id' ORDER BY r.revision),'[]'::jsonb),
      'next_cursor',coalesce(max(r.revision),p_after))
      INTO result_doc
      FROM (SELECT * FROM tess_sync_private.records
        WHERE owner_id=uid AND module=p_module AND revision>p_after
        ORDER BY revision LIMIT p_limit) r;
    RETURN result_doc;
END;
$$;
REVOKE ALL ON FUNCTION tess_sync_private.push(text,text,text,uuid,bigint,jsonb,boolean) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION tess_sync_private.pull(text,bigint,integer) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION tess_sync_private.push(text,text,text,uuid,bigint,jsonb,boolean) TO authenticated;
GRANT EXECUTE ON FUNCTION tess_sync_private.pull(text,bigint,integer) TO authenticated;
-- Public invoker wrappers expose only the intended RPC surface.
CREATE FUNCTION public.tess_sync_push_v1(
    p_module text,p_collection text,p_record_id text,p_operation_id uuid,
    p_expected_revision bigint,p_payload jsonb,p_deleted boolean
) RETURNS jsonb LANGUAGE sql SECURITY INVOKER SET search_path = '' AS $$
  SELECT tess_sync_private.push(p_module,p_collection,p_record_id,p_operation_id,p_expected_revision,p_payload,p_deleted);
$$;
CREATE FUNCTION public.tess_sync_pull_v1(p_module text,p_after bigint,p_limit integer)
RETURNS jsonb LANGUAGE sql SECURITY INVOKER SET search_path = '' AS $$
  SELECT tess_sync_private.pull(p_module,p_after,p_limit);
$$;
REVOKE ALL ON FUNCTION public.tess_sync_push_v1(text,text,text,uuid,bigint,jsonb,boolean) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.tess_sync_pull_v1(text,bigint,integer) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.tess_sync_push_v1(text,text,text,uuid,bigint,jsonb,boolean) TO authenticated;
GRANT EXECUTE ON FUNCTION public.tess_sync_pull_v1(text,bigint,integer) TO authenticated;
