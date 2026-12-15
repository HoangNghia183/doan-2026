--
-- PostgreSQL database dump
--

\restrict 1RKQaFQfyFy5QpPH2g63Xqagj5Xf5sAhoHbFHyCOhomL9zvWbhFlR71ZwsiwjAk

-- Dumped from database version 16.12 (Debian 16.12-1.pgdg12+1)
-- Dumped by pg_dump version 16.12 (Debian 16.12-1.pgdg12+1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: uuid-ossp; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS "uuid-ossp" WITH SCHEMA public;


--
-- Name: EXTENSION "uuid-ossp"; Type: COMMENT; Schema: -; Owner: 
--

COMMENT ON EXTENSION "uuid-ossp" IS 'generate universally unique identifiers (UUIDs)';


--
-- Name: vector; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA public;


--
-- Name: EXTENSION vector; Type: COMMENT; Schema: -; Owner: 
--

COMMENT ON EXTENSION vector IS 'vector data type and ivfflat and hnsw access methods';


--
-- Name: aiprovider; Type: TYPE; Schema: public; Owner: chatbot
--

CREATE TYPE public.aiprovider AS ENUM (
    'OPENAI',
    'GEMINI',
    'DEEPSEEK'
);


ALTER TYPE public.aiprovider OWNER TO chatbot;

--
-- Name: autoreplytype; Type: TYPE; Schema: public; Owner: chatbot
--

CREATE TYPE public.autoreplytype AS ENUM (
    'OUTSIDE_HOURS',
    'HOLIDAY',
    'BUSY'
);


ALTER TYPE public.autoreplytype OWNER TO chatbot;

--
-- Name: channelconnectionstatus; Type: TYPE; Schema: public; Owner: chatbot
--

CREATE TYPE public.channelconnectionstatus AS ENUM (
    'CONNECTED',
    'DISCONNECTED',
    'ERROR'
);


ALTER TYPE public.channelconnectionstatus OWNER TO chatbot;

--
-- Name: channeltype; Type: TYPE; Schema: public; Owner: chatbot
--

CREATE TYPE public.channeltype AS ENUM (
    'FACEBOOK',
    'WIDGET'
);


ALTER TYPE public.channeltype OWNER TO chatbot;

--
-- Name: conversationstatus; Type: TYPE; Schema: public; Owner: chatbot
--

CREATE TYPE public.conversationstatus AS ENUM (
    'AI_HANDLING',
    'STAFF_HANDLING',
    'RESOLVED',
    'CLOSED'
);


ALTER TYPE public.conversationstatus OWNER TO chatbot;

--
-- Name: fieldtype; Type: TYPE; Schema: public; Owner: chatbot
--

CREATE TYPE public.fieldtype AS ENUM (
    'text',
    'textarea',
    'number',
    'boolean',
    'select',
    'multiselect',
    'url',
    'date'
);


ALTER TYPE public.fieldtype OWNER TO chatbot;

--
-- Name: identitysuggestionstatus; Type: TYPE; Schema: public; Owner: chatbot
--

CREATE TYPE public.identitysuggestionstatus AS ENUM (
    'PENDING',
    'CONFIRMED',
    'REJECTED'
);


ALTER TYPE public.identitysuggestionstatus OWNER TO chatbot;

--
-- Name: knowledgebasetype; Type: TYPE; Schema: public; Owner: chatbot
--

CREATE TYPE public.knowledgebasetype AS ENUM (
    'FAQ',
    'DOCUMENT',
    'WEBSITE'
);


ALTER TYPE public.knowledgebasetype OWNER TO chatbot;

--
-- Name: messagesender; Type: TYPE; Schema: public; Owner: chatbot
--

CREATE TYPE public.messagesender AS ENUM (
    'CUSTOMER',
    'AI',
    'STAFF'
);


ALTER TYPE public.messagesender OWNER TO chatbot;

--
-- Name: userrole; Type: TYPE; Schema: public; Owner: chatbot
--

CREATE TYPE public.userrole AS ENUM (
    'ADMIN',
    'STAFF'
);


ALTER TYPE public.userrole OWNER TO chatbot;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: alembic_version; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.alembic_version (
    version_num character varying(32) NOT NULL
);


ALTER TABLE public.alembic_version OWNER TO chatbot;

--
-- Name: api_keys; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.api_keys (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    provider public.aiprovider NOT NULL,
    display_name character varying(255),
    key_encrypted text NOT NULL,
    is_active boolean NOT NULL,
    is_primary boolean NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    model_name character varying(100),
    base_url character varying(500),
    is_primary_chat boolean NOT NULL,
    is_primary_embedding boolean NOT NULL,
    model_type integer,
    priority_chat integer,
    priority_embedding integer
);


ALTER TABLE public.api_keys OWNER TO chatbot;

--
-- Name: api_usage; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.api_usage (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    api_key_id uuid,
    conversation_id uuid,
    model character varying(100) NOT NULL,
    tokens_input integer NOT NULL,
    tokens_output integer NOT NULL,
    cost_usd numeric(10,6) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.api_usage OWNER TO chatbot;

--
-- Name: attendance_logs; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.attendance_logs (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid NOT NULL,
    org_id uuid NOT NULL,
    shift_id uuid,
    check_in_at timestamp with time zone NOT NULL,
    check_out_at timestamp with time zone,
    ip_address character varying(45),
    method character varying(10) DEFAULT 'manual'::character varying NOT NULL,
    note text,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.attendance_logs OWNER TO chatbot;

--
-- Name: auto_replies; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.auto_replies (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    type public.autoreplytype NOT NULL,
    message text NOT NULL,
    is_active boolean NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.auto_replies OWNER TO chatbot;

--
-- Name: business_hours; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.business_hours (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    day_of_week integer NOT NULL,
    start_time time without time zone NOT NULL,
    end_time time without time zone NOT NULL,
    is_active boolean NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.business_hours OWNER TO chatbot;

--
-- Name: canned_responses; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.canned_responses (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    shortcut character varying(50) NOT NULL,
    title character varying(255) NOT NULL,
    content text NOT NULL,
    tags character varying[],
    usage_count integer NOT NULL,
    is_active boolean NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.canned_responses OWNER TO chatbot;

--
-- Name: channel_connections; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.channel_connections (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    channel public.channeltype NOT NULL,
    channel_external_id character varying(255),
    access_token_encrypted text,
    refresh_token_encrypted text,
    verify_token character varying(255),
    token_expires_at timestamp with time zone,
    status public.channelconnectionstatus DEFAULT 'DISCONNECTED'::public.channelconnectionstatus NOT NULL,
    last_error text,
    config jsonb DEFAULT '{}'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    channel_app_id character varying(255),
    app_secret_encrypted text
);


ALTER TABLE public.channel_connections OWNER TO chatbot;

--
-- Name: contacts; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.contacts (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    conversation_id uuid NOT NULL,
    name character varying(255),
    email character varying(255),
    phone character varying(50),
    address text,
    is_verified boolean,
    verified_by uuid,
    source character varying(50),
    created_at timestamp without time zone,
    updated_at timestamp without time zone
);


ALTER TABLE public.contacts OWNER TO chatbot;

--
-- Name: conversations; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.conversations (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    customer_id uuid,
    assigned_staff_id uuid,
    status public.conversationstatus NOT NULL,
    channel character varying(50) NOT NULL,
    ai_messages_count integer NOT NULL,
    staff_messages_count integer NOT NULL,
    ai_confidence_avg double precision,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    resolved_at timestamp with time zone,
    guest_id character varying(100),
    needs_human_review boolean DEFAULT false NOT NULL,
    handoff_reason text,
    handoff_at timestamp with time zone,
    csat_score integer,
    csat_comment text,
    csat_submitted_at timestamp with time zone,
    detected_language character varying(10),
    extra_data jsonb DEFAULT '{}'::jsonb NOT NULL
);


ALTER TABLE public.conversations OWNER TO chatbot;

--
-- Name: customers; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.customers (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    external_id character varying(255),
    name character varying(255),
    email character varying(255),
    phone character varying(50),
    extra_data json,
    first_contact timestamp with time zone DEFAULT now() NOT NULL,
    last_contact timestamp with time zone DEFAULT now() NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.customers OWNER TO chatbot;

--
-- Name: external_user_identities; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.external_user_identities (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    channel public.channeltype NOT NULL,
    external_user_id character varying(255) NOT NULL,
    channel_external_id character varying(255),
    customer_id uuid,
    profile jsonb DEFAULT '{}'::jsonb NOT NULL,
    notes text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.external_user_identities OWNER TO chatbot;

--
-- Name: global_config; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.global_config (
    id uuid NOT NULL,
    key character varying(100) NOT NULL,
    value jsonb,
    description text,
    updated_by uuid,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.global_config OWNER TO chatbot;

--
-- Name: holidays; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.holidays (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    date date NOT NULL,
    name character varying(255) NOT NULL,
    source character varying(50) DEFAULT 'manual'::character varying NOT NULL,
    is_active boolean DEFAULT true NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.holidays OWNER TO chatbot;

--
-- Name: identity_suggestions; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.identity_suggestions (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    conversation_id uuid NOT NULL,
    source_channel public.channeltype NOT NULL,
    suggested_name character varying(255),
    suggested_email character varying(255),
    suggested_phone character varying(50),
    extracted_from_message_id uuid,
    resolved_customer_id uuid,
    status public.identitysuggestionstatus DEFAULT 'PENDING'::public.identitysuggestionstatus NOT NULL,
    review_note text,
    reviewed_by_user_id uuid,
    reviewed_at timestamp with time zone,
    raw_extraction jsonb DEFAULT '{}'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.identity_suggestions OWNER TO chatbot;

--
-- Name: kb_documents; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.kb_documents (
    id uuid NOT NULL,
    title character varying(500) NOT NULL,
    content text NOT NULL,
    source_url character varying(500),
    file_path character varying(500),
    embedding public.vector(768),
    extra_data json,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    organization_id uuid NOT NULL,
    tags character varying[] DEFAULT ARRAY[]::character varying[] NOT NULL,
    is_active boolean DEFAULT true NOT NULL
);


ALTER TABLE public.kb_documents OWNER TO chatbot;

--
-- Name: knowledge_bases; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.knowledge_bases (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    name character varying(255) NOT NULL,
    type public.knowledgebasetype NOT NULL,
    is_active boolean NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.knowledge_bases OWNER TO chatbot;

--
-- Name: leave_requests; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.leave_requests (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid NOT NULL,
    org_id uuid NOT NULL,
    leave_type character varying(20) DEFAULT 'annual'::character varying NOT NULL,
    start_date date NOT NULL,
    end_date date NOT NULL,
    reason text,
    status character varying(20) DEFAULT 'pending'::character varying NOT NULL,
    reviewed_by uuid,
    reviewed_at timestamp with time zone,
    review_note text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.leave_requests OWNER TO chatbot;

--
-- Name: messages; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.messages (
    id uuid NOT NULL,
    conversation_id uuid NOT NULL,
    sender public.messagesender NOT NULL,
    content text NOT NULL,
    extra_data json,
    confidence double precision,
    model_used character varying(100),
    tokens_input integer,
    tokens_output integer,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    external_message_id character varying(255),
    raw_payload jsonb
);


ALTER TABLE public.messages OWNER TO chatbot;

--
-- Name: orders; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.orders (
    id uuid NOT NULL,
    customer_id uuid,
    external_order_id character varying(255) NOT NULL,
    total_amount character varying(50),
    status character varying(100),
    items json,
    extra_data json,
    order_date timestamp with time zone,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    organization_id uuid NOT NULL,
    synced_at timestamp with time zone,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    customer_phone character varying(50),
    customer_name character varying(255),
    customer_email character varying(255),
    subtotal character varying(50),
    discount_amount character varying(50),
    shipping_fee character varying(50),
    currency character varying(10),
    payment_status character varying(50),
    shipping_address character varying(1000),
    tracking_code character varying(255),
    tracking_url character varying(1000),
    carrier character varying(100)
);


ALTER TABLE public.orders OWNER TO chatbot;

--
-- Name: organizations; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.organizations (
    id uuid NOT NULL,
    name character varying(255) NOT NULL,
    slug character varying(100) NOT NULL,
    product_sync_config json,
    settings json NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    order_sync_config json
);


ALTER TABLE public.organizations OWNER TO chatbot;

--
-- Name: product_categories; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.product_categories (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    source_cat_id character varying(255),
    name character varying(500) NOT NULL,
    full_path character varying(2000),
    description text,
    parent_id uuid,
    embedding public.vector,
    raw_data json,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.product_categories OWNER TO chatbot;

--
-- Name: product_field_definitions; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.product_field_definitions (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    field_key character varying(100) NOT NULL,
    field_label character varying(200) NOT NULL,
    field_type public.fieldtype DEFAULT 'text'::public.fieldtype NOT NULL,
    is_required boolean DEFAULT false NOT NULL,
    include_in_ai boolean DEFAULT true NOT NULL,
    display_order integer DEFAULT 0 NOT NULL,
    validation_rules json DEFAULT '{}'::json NOT NULL,
    default_value json,
    external_mapping_path character varying(500),
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.product_field_definitions OWNER TO chatbot;

--
-- Name: product_field_values; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.product_field_values (
    id uuid NOT NULL,
    product_id uuid NOT NULL,
    field_definition_id uuid NOT NULL,
    value json,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.product_field_values OWNER TO chatbot;

--
-- Name: product_variants; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.product_variants (
    id uuid NOT NULL,
    product_id uuid NOT NULL,
    sku character varying(255),
    price character varying(50),
    stock character varying(50),
    attributes json,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    embedding public.vector
);


ALTER TABLE public.product_variants OWNER TO chatbot;

--
-- Name: products; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.products (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    external_id character varying(255) NOT NULL,
    name character varying(500) NOT NULL,
    description text,
    images character varying[],
    embedding public.vector(768),
    extra_data json,
    is_active boolean NOT NULL,
    synced_at timestamp with time zone,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    thumbnail_url character varying(2000),
    brand character varying(500),
    base_price numeric,
    average_rating numeric,
    category_id uuid
);


ALTER TABLE public.products OWNER TO chatbot;

--
-- Name: prompt_templates; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.prompt_templates (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    name character varying(255) NOT NULL,
    type character varying(50) NOT NULL,
    template text NOT NULL,
    variables json,
    is_default boolean NOT NULL,
    is_active boolean NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    category character varying(100) NOT NULL,
    embedding public.vector,
    needs_products boolean DEFAULT true NOT NULL,
    needs_knowledge_base boolean DEFAULT false NOT NULL,
    trigger_mode character varying(50) DEFAULT 'semantic'::character varying NOT NULL,
    trigger_intent character varying(100),
    priority integer DEFAULT 100 NOT NULL
);


ALTER TABLE public.prompt_templates OWNER TO chatbot;

--
-- Name: shift_swap_requests; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.shift_swap_requests (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    requester_id uuid NOT NULL,
    requester_schedule_id uuid NOT NULL,
    target_user_id uuid NOT NULL,
    target_schedule_id uuid NOT NULL,
    week_start_date date,
    status character varying(20) DEFAULT 'pending'::character varying NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.shift_swap_requests OWNER TO chatbot;

--
-- Name: staff_online_sessions; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.staff_online_sessions (
    id uuid NOT NULL,
    user_id uuid NOT NULL,
    online_at timestamp with time zone DEFAULT now() NOT NULL,
    offline_at timestamp with time zone,
    duration_minutes integer
);


ALTER TABLE public.staff_online_sessions OWNER TO chatbot;

--
-- Name: staff_schedules; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.staff_schedules (
    id uuid NOT NULL,
    user_id uuid NOT NULL,
    day_of_week integer NOT NULL,
    start_time time without time zone NOT NULL,
    end_time time without time zone NOT NULL,
    is_active boolean DEFAULT true NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    work_shift_id uuid,
    status character varying(20) DEFAULT 'pending'::character varying NOT NULL,
    week_start_date date,
    auto_assigned boolean DEFAULT false NOT NULL
);


ALTER TABLE public.staff_schedules OWNER TO chatbot;

--
-- Name: system_logs; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.system_logs (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    log_type character varying(50) NOT NULL,
    level character varying(20) NOT NULL,
    message text NOT NULL,
    extra_data json,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.system_logs OWNER TO chatbot;

--
-- Name: tax_events; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.tax_events (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    organization_id uuid NOT NULL,
    title character varying(255) NOT NULL,
    description text,
    due_date date NOT NULL,
    is_recurring boolean DEFAULT false NOT NULL,
    recurrence_rule character varying(100),
    is_completed boolean DEFAULT false NOT NULL,
    category character varying(50),
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.tax_events OWNER TO chatbot;

--
-- Name: users; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.users (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    email character varying(255) NOT NULL,
    password_hash character varying(255) NOT NULL,
    full_name character varying(255),
    role public.userrole NOT NULL,
    is_active boolean NOT NULL,
    last_login timestamp with time zone,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    is_online boolean DEFAULT false NOT NULL,
    last_online_at timestamp with time zone,
    phone character varying(50),
    address text,
    facebook_url character varying(500),
    avatar_url character varying(1000),
    username character varying(100)
);


ALTER TABLE public.users OWNER TO chatbot;

--
-- Name: work_shifts; Type: TABLE; Schema: public; Owner: chatbot
--

CREATE TABLE public.work_shifts (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    name character varying(100) NOT NULL,
    day_of_week integer NOT NULL,
    start_time time without time zone NOT NULL,
    end_time time without time zone NOT NULL,
    max_staff integer DEFAULT 1 NOT NULL,
    is_active boolean DEFAULT true NOT NULL,
    created_by uuid,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    registration_deadline_day integer DEFAULT 5 NOT NULL,
    registration_deadline_time time without time zone DEFAULT '22:00:00'::time without time zone NOT NULL
);


ALTER TABLE public.work_shifts OWNER TO chatbot;

--
-- Name: alembic_version alembic_version_pkc; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.alembic_version
    ADD CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num);


--
-- Name: api_keys api_keys_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.api_keys
    ADD CONSTRAINT api_keys_pkey PRIMARY KEY (id);


--
-- Name: api_usage api_usage_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.api_usage
    ADD CONSTRAINT api_usage_pkey PRIMARY KEY (id);


--
-- Name: attendance_logs attendance_logs_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.attendance_logs
    ADD CONSTRAINT attendance_logs_pkey PRIMARY KEY (id);


--
-- Name: auto_replies auto_replies_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.auto_replies
    ADD CONSTRAINT auto_replies_pkey PRIMARY KEY (id);


--
-- Name: auto_replies auto_replies_type_key; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.auto_replies
    ADD CONSTRAINT auto_replies_type_key UNIQUE (type);


--
-- Name: business_hours business_hours_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.business_hours
    ADD CONSTRAINT business_hours_pkey PRIMARY KEY (id);


--
-- Name: canned_responses canned_responses_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.canned_responses
    ADD CONSTRAINT canned_responses_pkey PRIMARY KEY (id);


--
-- Name: channel_connections channel_connections_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.channel_connections
    ADD CONSTRAINT channel_connections_pkey PRIMARY KEY (id);


--
-- Name: contacts contacts_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.contacts
    ADD CONSTRAINT contacts_pkey PRIMARY KEY (id);


--
-- Name: conversations conversations_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.conversations
    ADD CONSTRAINT conversations_pkey PRIMARY KEY (id);


--
-- Name: customers customers_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.customers
    ADD CONSTRAINT customers_pkey PRIMARY KEY (id);


--
-- Name: external_user_identities external_user_identities_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.external_user_identities
    ADD CONSTRAINT external_user_identities_pkey PRIMARY KEY (id);


--
-- Name: global_config global_config_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.global_config
    ADD CONSTRAINT global_config_pkey PRIMARY KEY (id);


--
-- Name: holidays holidays_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.holidays
    ADD CONSTRAINT holidays_pkey PRIMARY KEY (id);


--
-- Name: identity_suggestions identity_suggestions_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.identity_suggestions
    ADD CONSTRAINT identity_suggestions_pkey PRIMARY KEY (id);


--
-- Name: kb_documents kb_documents_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.kb_documents
    ADD CONSTRAINT kb_documents_pkey PRIMARY KEY (id);


--
-- Name: knowledge_bases knowledge_bases_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.knowledge_bases
    ADD CONSTRAINT knowledge_bases_pkey PRIMARY KEY (id);


--
-- Name: leave_requests leave_requests_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.leave_requests
    ADD CONSTRAINT leave_requests_pkey PRIMARY KEY (id);


--
-- Name: messages messages_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.messages
    ADD CONSTRAINT messages_pkey PRIMARY KEY (id);


--
-- Name: orders orders_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.orders
    ADD CONSTRAINT orders_pkey PRIMARY KEY (id);


--
-- Name: organizations organizations_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.organizations
    ADD CONSTRAINT organizations_pkey PRIMARY KEY (id);


--
-- Name: product_categories product_categories_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.product_categories
    ADD CONSTRAINT product_categories_pkey PRIMARY KEY (id);


--
-- Name: product_field_definitions product_field_definitions_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.product_field_definitions
    ADD CONSTRAINT product_field_definitions_pkey PRIMARY KEY (id);


--
-- Name: product_field_values product_field_values_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.product_field_values
    ADD CONSTRAINT product_field_values_pkey PRIMARY KEY (id);


--
-- Name: product_variants product_variants_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.product_variants
    ADD CONSTRAINT product_variants_pkey PRIMARY KEY (id);


--
-- Name: products products_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.products
    ADD CONSTRAINT products_pkey PRIMARY KEY (id);


--
-- Name: prompt_templates prompt_templates_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.prompt_templates
    ADD CONSTRAINT prompt_templates_pkey PRIMARY KEY (id);


--
-- Name: shift_swap_requests shift_swap_requests_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.shift_swap_requests
    ADD CONSTRAINT shift_swap_requests_pkey PRIMARY KEY (id);


--
-- Name: staff_online_sessions staff_online_sessions_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.staff_online_sessions
    ADD CONSTRAINT staff_online_sessions_pkey PRIMARY KEY (id);


--
-- Name: staff_schedules staff_schedules_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.staff_schedules
    ADD CONSTRAINT staff_schedules_pkey PRIMARY KEY (id);


--
-- Name: system_logs system_logs_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.system_logs
    ADD CONSTRAINT system_logs_pkey PRIMARY KEY (id);


--
-- Name: tax_events tax_events_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.tax_events
    ADD CONSTRAINT tax_events_pkey PRIMARY KEY (id);


--
-- Name: channel_connections uix_channel_connections_org_channel; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.channel_connections
    ADD CONSTRAINT uix_channel_connections_org_channel UNIQUE (organization_id, channel);


--
-- Name: external_user_identities uix_external_user_identity_org_channel_user; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.external_user_identities
    ADD CONSTRAINT uix_external_user_identity_org_channel_user UNIQUE (organization_id, channel, external_user_id);


--
-- Name: messages uix_messages_conversation_external_message_id; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.messages
    ADD CONSTRAINT uix_messages_conversation_external_message_id UNIQUE (conversation_id, external_message_id);


--
-- Name: orders uix_orders_org_external_id; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.orders
    ADD CONSTRAINT uix_orders_org_external_id UNIQUE (organization_id, external_order_id);


--
-- Name: product_field_definitions uq_org_field_key; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.product_field_definitions
    ADD CONSTRAINT uq_org_field_key UNIQUE (organization_id, field_key);


--
-- Name: product_categories uq_org_source_cat; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.product_categories
    ADD CONSTRAINT uq_org_source_cat UNIQUE (organization_id, source_cat_id);


--
-- Name: product_field_values uq_product_field; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.product_field_values
    ADD CONSTRAINT uq_product_field UNIQUE (product_id, field_definition_id);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- Name: work_shifts work_shifts_pkey; Type: CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.work_shifts
    ADD CONSTRAINT work_shifts_pkey PRIMARY KEY (id);


--
-- Name: ix_api_keys_organization_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_api_keys_organization_id ON public.api_keys USING btree (organization_id);


--
-- Name: ix_api_usage_api_key_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_api_usage_api_key_id ON public.api_usage USING btree (api_key_id);


--
-- Name: ix_api_usage_conversation_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_api_usage_conversation_id ON public.api_usage USING btree (conversation_id);


--
-- Name: ix_api_usage_created_at; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_api_usage_created_at ON public.api_usage USING btree (created_at);


--
-- Name: ix_api_usage_organization_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_api_usage_organization_id ON public.api_usage USING btree (organization_id);


--
-- Name: ix_attendance_logs_check_in_at; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_attendance_logs_check_in_at ON public.attendance_logs USING btree (check_in_at);


--
-- Name: ix_attendance_logs_org_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_attendance_logs_org_id ON public.attendance_logs USING btree (org_id);


--
-- Name: ix_attendance_logs_shift_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_attendance_logs_shift_id ON public.attendance_logs USING btree (shift_id);


--
-- Name: ix_attendance_logs_user_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_attendance_logs_user_id ON public.attendance_logs USING btree (user_id);


--
-- Name: ix_auto_replies_organization_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_auto_replies_organization_id ON public.auto_replies USING btree (organization_id);


--
-- Name: ix_business_hours_organization_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_business_hours_organization_id ON public.business_hours USING btree (organization_id);


--
-- Name: ix_canned_responses_organization_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_canned_responses_organization_id ON public.canned_responses USING btree (organization_id);


--
-- Name: ix_canned_responses_shortcut; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_canned_responses_shortcut ON public.canned_responses USING btree (shortcut);


--
-- Name: ix_channel_connections_channel; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_channel_connections_channel ON public.channel_connections USING btree (channel);


--
-- Name: ix_channel_connections_channel_external_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_channel_connections_channel_external_id ON public.channel_connections USING btree (channel_external_id);


--
-- Name: ix_channel_connections_organization_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_channel_connections_organization_id ON public.channel_connections USING btree (organization_id);


--
-- Name: ix_channel_connections_status; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_channel_connections_status ON public.channel_connections USING btree (status);


--
-- Name: ix_conversations_assigned_staff_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_conversations_assigned_staff_id ON public.conversations USING btree (assigned_staff_id);


--
-- Name: ix_conversations_created_at; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_conversations_created_at ON public.conversations USING btree (created_at);


--
-- Name: ix_conversations_customer_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_conversations_customer_id ON public.conversations USING btree (customer_id);


--
-- Name: ix_conversations_guest_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_conversations_guest_id ON public.conversations USING btree (guest_id);


--
-- Name: ix_conversations_needs_human_review; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_conversations_needs_human_review ON public.conversations USING btree (needs_human_review);


--
-- Name: ix_conversations_organization_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_conversations_organization_id ON public.conversations USING btree (organization_id);


--
-- Name: ix_conversations_status; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_conversations_status ON public.conversations USING btree (status);


--
-- Name: ix_customers_email; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_customers_email ON public.customers USING btree (email);


--
-- Name: ix_customers_external_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_customers_external_id ON public.customers USING btree (external_id);


--
-- Name: ix_customers_organization_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_customers_organization_id ON public.customers USING btree (organization_id);


--
-- Name: ix_external_user_identities_channel; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_external_user_identities_channel ON public.external_user_identities USING btree (channel);


--
-- Name: ix_external_user_identities_channel_external_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_external_user_identities_channel_external_id ON public.external_user_identities USING btree (channel_external_id);


--
-- Name: ix_external_user_identities_customer_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_external_user_identities_customer_id ON public.external_user_identities USING btree (customer_id);


--
-- Name: ix_external_user_identities_external_user_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_external_user_identities_external_user_id ON public.external_user_identities USING btree (external_user_id);


--
-- Name: ix_external_user_identities_organization_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_external_user_identities_organization_id ON public.external_user_identities USING btree (organization_id);


--
-- Name: ix_global_config_key; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE UNIQUE INDEX ix_global_config_key ON public.global_config USING btree (key);


--
-- Name: ix_holidays_date; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_holidays_date ON public.holidays USING btree (date);


--
-- Name: ix_holidays_organization_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_holidays_organization_id ON public.holidays USING btree (organization_id);


--
-- Name: ix_identity_suggestions_conversation_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_identity_suggestions_conversation_id ON public.identity_suggestions USING btree (conversation_id);


--
-- Name: ix_identity_suggestions_extracted_from_message_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_identity_suggestions_extracted_from_message_id ON public.identity_suggestions USING btree (extracted_from_message_id);


--
-- Name: ix_identity_suggestions_organization_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_identity_suggestions_organization_id ON public.identity_suggestions USING btree (organization_id);


--
-- Name: ix_identity_suggestions_resolved_customer_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_identity_suggestions_resolved_customer_id ON public.identity_suggestions USING btree (resolved_customer_id);


--
-- Name: ix_identity_suggestions_reviewed_by_user_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_identity_suggestions_reviewed_by_user_id ON public.identity_suggestions USING btree (reviewed_by_user_id);


--
-- Name: ix_identity_suggestions_source_channel; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_identity_suggestions_source_channel ON public.identity_suggestions USING btree (source_channel);


--
-- Name: ix_identity_suggestions_status; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_identity_suggestions_status ON public.identity_suggestions USING btree (status);


--
-- Name: ix_identity_suggestions_suggested_email; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_identity_suggestions_suggested_email ON public.identity_suggestions USING btree (suggested_email);


--
-- Name: ix_identity_suggestions_suggested_phone; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_identity_suggestions_suggested_phone ON public.identity_suggestions USING btree (suggested_phone);


--
-- Name: ix_kb_documents_organization_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_kb_documents_organization_id ON public.kb_documents USING btree (organization_id);


--
-- Name: ix_knowledge_bases_organization_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_knowledge_bases_organization_id ON public.knowledge_bases USING btree (organization_id);


--
-- Name: ix_leave_requests_org_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_leave_requests_org_id ON public.leave_requests USING btree (org_id);


--
-- Name: ix_leave_requests_status; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_leave_requests_status ON public.leave_requests USING btree (status);


--
-- Name: ix_leave_requests_user_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_leave_requests_user_id ON public.leave_requests USING btree (user_id);


--
-- Name: ix_messages_conversation_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_messages_conversation_id ON public.messages USING btree (conversation_id);


--
-- Name: ix_messages_created_at; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_messages_created_at ON public.messages USING btree (created_at);


--
-- Name: ix_messages_external_message_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_messages_external_message_id ON public.messages USING btree (external_message_id);


--
-- Name: ix_orders_customer_email; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_orders_customer_email ON public.orders USING btree (customer_email);


--
-- Name: ix_orders_customer_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_orders_customer_id ON public.orders USING btree (customer_id);


--
-- Name: ix_orders_customer_phone; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_orders_customer_phone ON public.orders USING btree (customer_phone);


--
-- Name: ix_orders_external_order_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_orders_external_order_id ON public.orders USING btree (external_order_id);


--
-- Name: ix_orders_organization_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_orders_organization_id ON public.orders USING btree (organization_id);


--
-- Name: ix_orders_status; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_orders_status ON public.orders USING btree (status);


--
-- Name: ix_organizations_slug; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE UNIQUE INDEX ix_organizations_slug ON public.organizations USING btree (slug);


--
-- Name: ix_product_categories_organization_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_product_categories_organization_id ON public.product_categories USING btree (organization_id);


--
-- Name: ix_product_field_definitions_organization_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_product_field_definitions_organization_id ON public.product_field_definitions USING btree (organization_id);


--
-- Name: ix_product_field_values_field_definition_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_product_field_values_field_definition_id ON public.product_field_values USING btree (field_definition_id);


--
-- Name: ix_product_field_values_product_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_product_field_values_product_id ON public.product_field_values USING btree (product_id);


--
-- Name: ix_product_variants_product_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_product_variants_product_id ON public.product_variants USING btree (product_id);


--
-- Name: ix_product_variants_sku; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_product_variants_sku ON public.product_variants USING btree (sku);


--
-- Name: ix_products_category_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_products_category_id ON public.products USING btree (category_id);


--
-- Name: ix_products_external_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_products_external_id ON public.products USING btree (external_id);


--
-- Name: ix_products_organization_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_products_organization_id ON public.products USING btree (organization_id);


--
-- Name: ix_prompt_templates_category; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_prompt_templates_category ON public.prompt_templates USING btree (category);


--
-- Name: ix_prompt_templates_organization_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_prompt_templates_organization_id ON public.prompt_templates USING btree (organization_id);


--
-- Name: ix_prompt_templates_trigger_intent; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_prompt_templates_trigger_intent ON public.prompt_templates USING btree (trigger_intent);


--
-- Name: ix_shift_swap_requests_organization_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_shift_swap_requests_organization_id ON public.shift_swap_requests USING btree (organization_id);


--
-- Name: ix_shift_swap_requests_requester_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_shift_swap_requests_requester_id ON public.shift_swap_requests USING btree (requester_id);


--
-- Name: ix_shift_swap_requests_target_user_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_shift_swap_requests_target_user_id ON public.shift_swap_requests USING btree (target_user_id);


--
-- Name: ix_staff_online_sessions_user_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_staff_online_sessions_user_id ON public.staff_online_sessions USING btree (user_id);


--
-- Name: ix_staff_schedules_user_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_staff_schedules_user_id ON public.staff_schedules USING btree (user_id);


--
-- Name: ix_staff_schedules_week_start_date; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_staff_schedules_week_start_date ON public.staff_schedules USING btree (week_start_date);


--
-- Name: ix_staff_schedules_work_shift_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_staff_schedules_work_shift_id ON public.staff_schedules USING btree (work_shift_id);


--
-- Name: ix_system_logs_created_at; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_system_logs_created_at ON public.system_logs USING btree (created_at);


--
-- Name: ix_system_logs_level; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_system_logs_level ON public.system_logs USING btree (level);


--
-- Name: ix_system_logs_log_type; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_system_logs_log_type ON public.system_logs USING btree (log_type);


--
-- Name: ix_system_logs_organization_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_system_logs_organization_id ON public.system_logs USING btree (organization_id);


--
-- Name: ix_tax_events_due_date; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_tax_events_due_date ON public.tax_events USING btree (due_date);


--
-- Name: ix_tax_events_organization_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_tax_events_organization_id ON public.tax_events USING btree (organization_id);


--
-- Name: ix_users_email; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE UNIQUE INDEX ix_users_email ON public.users USING btree (email);


--
-- Name: ix_users_organization_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_users_organization_id ON public.users USING btree (organization_id);


--
-- Name: ix_users_username; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_users_username ON public.users USING btree (username);


--
-- Name: ix_work_shifts_organization_id; Type: INDEX; Schema: public; Owner: chatbot
--

CREATE INDEX ix_work_shifts_organization_id ON public.work_shifts USING btree (organization_id);


--
-- Name: api_keys api_keys_organization_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.api_keys
    ADD CONSTRAINT api_keys_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;


--
-- Name: api_usage api_usage_api_key_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.api_usage
    ADD CONSTRAINT api_usage_api_key_id_fkey FOREIGN KEY (api_key_id) REFERENCES public.api_keys(id) ON DELETE SET NULL;


--
-- Name: api_usage api_usage_conversation_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.api_usage
    ADD CONSTRAINT api_usage_conversation_id_fkey FOREIGN KEY (conversation_id) REFERENCES public.conversations(id) ON DELETE SET NULL;


--
-- Name: api_usage api_usage_organization_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.api_usage
    ADD CONSTRAINT api_usage_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;


--
-- Name: attendance_logs attendance_logs_org_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.attendance_logs
    ADD CONSTRAINT attendance_logs_org_id_fkey FOREIGN KEY (org_id) REFERENCES public.organizations(id) ON DELETE CASCADE;


--
-- Name: attendance_logs attendance_logs_shift_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.attendance_logs
    ADD CONSTRAINT attendance_logs_shift_id_fkey FOREIGN KEY (shift_id) REFERENCES public.work_shifts(id) ON DELETE SET NULL;


--
-- Name: attendance_logs attendance_logs_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.attendance_logs
    ADD CONSTRAINT attendance_logs_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: auto_replies auto_replies_organization_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.auto_replies
    ADD CONSTRAINT auto_replies_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;


--
-- Name: business_hours business_hours_organization_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.business_hours
    ADD CONSTRAINT business_hours_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;


--
-- Name: canned_responses canned_responses_organization_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.canned_responses
    ADD CONSTRAINT canned_responses_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;


--
-- Name: channel_connections channel_connections_organization_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.channel_connections
    ADD CONSTRAINT channel_connections_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;


--
-- Name: contacts contacts_conversation_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.contacts
    ADD CONSTRAINT contacts_conversation_id_fkey FOREIGN KEY (conversation_id) REFERENCES public.conversations(id);


--
-- Name: contacts contacts_organization_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.contacts
    ADD CONSTRAINT contacts_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id);


--
-- Name: contacts contacts_verified_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.contacts
    ADD CONSTRAINT contacts_verified_by_fkey FOREIGN KEY (verified_by) REFERENCES public.users(id);


--
-- Name: conversations conversations_assigned_staff_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.conversations
    ADD CONSTRAINT conversations_assigned_staff_id_fkey FOREIGN KEY (assigned_staff_id) REFERENCES public.users(id) ON DELETE SET NULL;


--
-- Name: conversations conversations_customer_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.conversations
    ADD CONSTRAINT conversations_customer_id_fkey FOREIGN KEY (customer_id) REFERENCES public.customers(id) ON DELETE SET NULL;


--
-- Name: conversations conversations_organization_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.conversations
    ADD CONSTRAINT conversations_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;


--
-- Name: customers customers_organization_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.customers
    ADD CONSTRAINT customers_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;


--
-- Name: external_user_identities external_user_identities_customer_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.external_user_identities
    ADD CONSTRAINT external_user_identities_customer_id_fkey FOREIGN KEY (customer_id) REFERENCES public.customers(id) ON DELETE SET NULL;


--
-- Name: external_user_identities external_user_identities_organization_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.external_user_identities
    ADD CONSTRAINT external_user_identities_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;


--
-- Name: kb_documents fk_kb_documents_organization_id; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.kb_documents
    ADD CONSTRAINT fk_kb_documents_organization_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;


--
-- Name: orders fk_orders_organization_id; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.orders
    ADD CONSTRAINT fk_orders_organization_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;


--
-- Name: products fk_products_category_id; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.products
    ADD CONSTRAINT fk_products_category_id FOREIGN KEY (category_id) REFERENCES public.product_categories(id) ON DELETE SET NULL;


--
-- Name: staff_schedules fk_staff_schedules_work_shift_id; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.staff_schedules
    ADD CONSTRAINT fk_staff_schedules_work_shift_id FOREIGN KEY (work_shift_id) REFERENCES public.work_shifts(id) ON DELETE CASCADE;


--
-- Name: global_config global_config_updated_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.global_config
    ADD CONSTRAINT global_config_updated_by_fkey FOREIGN KEY (updated_by) REFERENCES public.users(id) ON DELETE SET NULL;


--
-- Name: holidays holidays_organization_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.holidays
    ADD CONSTRAINT holidays_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;


--
-- Name: identity_suggestions identity_suggestions_conversation_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.identity_suggestions
    ADD CONSTRAINT identity_suggestions_conversation_id_fkey FOREIGN KEY (conversation_id) REFERENCES public.conversations(id) ON DELETE CASCADE;


--
-- Name: identity_suggestions identity_suggestions_extracted_from_message_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.identity_suggestions
    ADD CONSTRAINT identity_suggestions_extracted_from_message_id_fkey FOREIGN KEY (extracted_from_message_id) REFERENCES public.messages(id) ON DELETE SET NULL;


--
-- Name: identity_suggestions identity_suggestions_organization_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.identity_suggestions
    ADD CONSTRAINT identity_suggestions_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;


--
-- Name: identity_suggestions identity_suggestions_resolved_customer_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.identity_suggestions
    ADD CONSTRAINT identity_suggestions_resolved_customer_id_fkey FOREIGN KEY (resolved_customer_id) REFERENCES public.customers(id) ON DELETE SET NULL;


--
-- Name: identity_suggestions identity_suggestions_reviewed_by_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.identity_suggestions
    ADD CONSTRAINT identity_suggestions_reviewed_by_user_id_fkey FOREIGN KEY (reviewed_by_user_id) REFERENCES public.users(id) ON DELETE SET NULL;


--
-- Name: knowledge_bases knowledge_bases_organization_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.knowledge_bases
    ADD CONSTRAINT knowledge_bases_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;


--
-- Name: leave_requests leave_requests_org_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.leave_requests
    ADD CONSTRAINT leave_requests_org_id_fkey FOREIGN KEY (org_id) REFERENCES public.organizations(id) ON DELETE CASCADE;


--
-- Name: leave_requests leave_requests_reviewed_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.leave_requests
    ADD CONSTRAINT leave_requests_reviewed_by_fkey FOREIGN KEY (reviewed_by) REFERENCES public.users(id) ON DELETE SET NULL;


--
-- Name: leave_requests leave_requests_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.leave_requests
    ADD CONSTRAINT leave_requests_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: messages messages_conversation_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.messages
    ADD CONSTRAINT messages_conversation_id_fkey FOREIGN KEY (conversation_id) REFERENCES public.conversations(id) ON DELETE CASCADE;


--
-- Name: orders orders_customer_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.orders
    ADD CONSTRAINT orders_customer_id_fkey FOREIGN KEY (customer_id) REFERENCES public.customers(id) ON DELETE SET NULL;


--
-- Name: product_categories product_categories_organization_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.product_categories
    ADD CONSTRAINT product_categories_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;


--
-- Name: product_categories product_categories_parent_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.product_categories
    ADD CONSTRAINT product_categories_parent_id_fkey FOREIGN KEY (parent_id) REFERENCES public.product_categories(id) ON DELETE SET NULL;


--
-- Name: product_field_definitions product_field_definitions_organization_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.product_field_definitions
    ADD CONSTRAINT product_field_definitions_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;


--
-- Name: product_field_values product_field_values_field_definition_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.product_field_values
    ADD CONSTRAINT product_field_values_field_definition_id_fkey FOREIGN KEY (field_definition_id) REFERENCES public.product_field_definitions(id) ON DELETE CASCADE;


--
-- Name: product_field_values product_field_values_product_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.product_field_values
    ADD CONSTRAINT product_field_values_product_id_fkey FOREIGN KEY (product_id) REFERENCES public.products(id) ON DELETE CASCADE;


--
-- Name: product_variants product_variants_product_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.product_variants
    ADD CONSTRAINT product_variants_product_id_fkey FOREIGN KEY (product_id) REFERENCES public.products(id) ON DELETE CASCADE;


--
-- Name: products products_organization_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.products
    ADD CONSTRAINT products_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;


--
-- Name: prompt_templates prompt_templates_organization_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.prompt_templates
    ADD CONSTRAINT prompt_templates_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;


--
-- Name: shift_swap_requests shift_swap_requests_organization_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.shift_swap_requests
    ADD CONSTRAINT shift_swap_requests_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;


--
-- Name: shift_swap_requests shift_swap_requests_requester_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.shift_swap_requests
    ADD CONSTRAINT shift_swap_requests_requester_id_fkey FOREIGN KEY (requester_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: shift_swap_requests shift_swap_requests_requester_schedule_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.shift_swap_requests
    ADD CONSTRAINT shift_swap_requests_requester_schedule_id_fkey FOREIGN KEY (requester_schedule_id) REFERENCES public.staff_schedules(id) ON DELETE CASCADE;


--
-- Name: shift_swap_requests shift_swap_requests_target_schedule_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.shift_swap_requests
    ADD CONSTRAINT shift_swap_requests_target_schedule_id_fkey FOREIGN KEY (target_schedule_id) REFERENCES public.staff_schedules(id) ON DELETE CASCADE;


--
-- Name: shift_swap_requests shift_swap_requests_target_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.shift_swap_requests
    ADD CONSTRAINT shift_swap_requests_target_user_id_fkey FOREIGN KEY (target_user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: staff_online_sessions staff_online_sessions_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.staff_online_sessions
    ADD CONSTRAINT staff_online_sessions_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: staff_schedules staff_schedules_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.staff_schedules
    ADD CONSTRAINT staff_schedules_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: system_logs system_logs_organization_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.system_logs
    ADD CONSTRAINT system_logs_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;


--
-- Name: tax_events tax_events_organization_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.tax_events
    ADD CONSTRAINT tax_events_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;


--
-- Name: users users_organization_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;


--
-- Name: work_shifts work_shifts_created_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.work_shifts
    ADD CONSTRAINT work_shifts_created_by_fkey FOREIGN KEY (created_by) REFERENCES public.users(id) ON DELETE SET NULL;


--
-- Name: work_shifts work_shifts_organization_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: chatbot
--

ALTER TABLE ONLY public.work_shifts
    ADD CONSTRAINT work_shifts_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;


--
-- PostgreSQL database dump complete
--

\unrestrict 1RKQaFQfyFy5QpPH2g63Xqagj5Xf5sAhoHbFHyCOhomL9zvWbhFlR71ZwsiwjAk

