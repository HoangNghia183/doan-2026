CREATE TABLE public.alembic_version (
    version_num character varying(32) NOT NULL
);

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

CREATE TABLE public.channel_connections (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    channel public.channeltype NOT NULL,
    channel_external_id character varying(255),
    access_token_encrypted text,
    refresh_token_encrypted text,
    verify_token character varying(255),
    token_expires_at timestamp with time zone,
    status public.channelconnectionstatus DEFAULT 'DISCONNECTED' NOT NULL,
    last_error text,
    config jsonb DEFAULT '{}' NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    channel_app_id character varying(255),
    app_secret_encrypted text
);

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
    extra_data jsonb DEFAULT '{}' NOT NULL
);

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

CREATE TABLE public.global_config (
    id uuid NOT NULL,
    key character varying(100) NOT NULL,
    value jsonb,
    description text,
    updated_by uuid,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);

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
    tags character varying[] DEFAULT '[]'[] NOT NULL,
    is_active boolean DEFAULT true NOT NULL
);

CREATE TABLE public.knowledge_bases (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    name character varying(255) NOT NULL,
    type public.knowledgebasetype NOT NULL,
    is_active boolean NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);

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

CREATE TABLE public.product_field_definitions (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    field_key character varying(100) NOT NULL,
    field_label character varying(200) NOT NULL,
    field_type public.fieldtype DEFAULT 'text' NOT NULL,
    is_required boolean DEFAULT false NOT NULL,
    include_in_ai boolean DEFAULT true NOT NULL,
    display_order integer DEFAULT 0 NOT NULL,
    validation_rules json DEFAULT '{}' NOT NULL,
    default_value json,
    external_mapping_path character varying(500),
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);

CREATE TABLE public.product_field_values (
    id uuid NOT NULL,
    product_id uuid NOT NULL,
    field_definition_id uuid NOT NULL,
    value json,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);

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
    trigger_mode character varying(50) DEFAULT 'semantic' NOT NULL,
    trigger_intent character varying(100),
    priority integer DEFAULT 100 NOT NULL
);

CREATE TABLE public.system_logs (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    log_type character varying(50) NOT NULL,
    level character varying(20) NOT NULL,
    message text NOT NULL,
    extra_data json,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);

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

ALTER TABLE ONLY public.alembic_version
    ADD CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num);

ALTER TABLE ONLY public.api_keys
    ADD CONSTRAINT api_keys_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.api_usage
    ADD CONSTRAINT api_usage_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.canned_responses
    ADD CONSTRAINT canned_responses_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.channel_connections
    ADD CONSTRAINT channel_connections_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.contacts
    ADD CONSTRAINT contacts_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.conversations
    ADD CONSTRAINT conversations_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.customers
    ADD CONSTRAINT customers_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.global_config
    ADD CONSTRAINT global_config_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.kb_documents
    ADD CONSTRAINT kb_documents_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.knowledge_bases
    ADD CONSTRAINT knowledge_bases_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.messages
    ADD CONSTRAINT messages_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.orders
    ADD CONSTRAINT orders_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.organizations
    ADD CONSTRAINT organizations_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.product_categories
    ADD CONSTRAINT product_categories_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.product_field_definitions
    ADD CONSTRAINT product_field_definitions_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.product_field_values
    ADD CONSTRAINT product_field_values_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.product_variants
    ADD CONSTRAINT product_variants_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.products
    ADD CONSTRAINT products_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.prompt_templates
    ADD CONSTRAINT prompt_templates_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.system_logs
    ADD CONSTRAINT system_logs_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.api_keys
    ADD CONSTRAINT api_keys_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;

ALTER TABLE ONLY public.api_usage
    ADD CONSTRAINT api_usage_api_key_id_fkey FOREIGN KEY (api_key_id) REFERENCES public.api_keys(id) ON DELETE SET NULL;

ALTER TABLE ONLY public.api_usage
    ADD CONSTRAINT api_usage_conversation_id_fkey FOREIGN KEY (conversation_id) REFERENCES public.conversations(id) ON DELETE SET NULL;

ALTER TABLE ONLY public.api_usage
    ADD CONSTRAINT api_usage_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;

ALTER TABLE ONLY public.canned_responses
    ADD CONSTRAINT canned_responses_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;

ALTER TABLE ONLY public.channel_connections
    ADD CONSTRAINT channel_connections_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;

ALTER TABLE ONLY public.contacts
    ADD CONSTRAINT contacts_conversation_id_fkey FOREIGN KEY (conversation_id) REFERENCES public.conversations(id);

ALTER TABLE ONLY public.contacts
    ADD CONSTRAINT contacts_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id);

ALTER TABLE ONLY public.contacts
    ADD CONSTRAINT contacts_verified_by_fkey FOREIGN KEY (verified_by) REFERENCES public.users(id);

ALTER TABLE ONLY public.conversations
    ADD CONSTRAINT conversations_assigned_staff_id_fkey FOREIGN KEY (assigned_staff_id) REFERENCES public.users(id) ON DELETE SET NULL;

ALTER TABLE ONLY public.conversations
    ADD CONSTRAINT conversations_customer_id_fkey FOREIGN KEY (customer_id) REFERENCES public.customers(id) ON DELETE SET NULL;

ALTER TABLE ONLY public.conversations
    ADD CONSTRAINT conversations_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;

ALTER TABLE ONLY public.customers
    ADD CONSTRAINT customers_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;

ALTER TABLE ONLY public.kb_documents
    ADD CONSTRAINT fk_kb_documents_organization_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;

ALTER TABLE ONLY public.orders
    ADD CONSTRAINT fk_orders_organization_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;

ALTER TABLE ONLY public.products
    ADD CONSTRAINT fk_products_category_id FOREIGN KEY (category_id) REFERENCES public.product_categories(id) ON DELETE SET NULL;

ALTER TABLE ONLY public.global_config
    ADD CONSTRAINT global_config_updated_by_fkey FOREIGN KEY (updated_by) REFERENCES public.users(id) ON DELETE SET NULL;

ALTER TABLE ONLY public.knowledge_bases
    ADD CONSTRAINT knowledge_bases_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;

ALTER TABLE ONLY public.messages
    ADD CONSTRAINT messages_conversation_id_fkey FOREIGN KEY (conversation_id) REFERENCES public.conversations(id) ON DELETE CASCADE;

ALTER TABLE ONLY public.orders
    ADD CONSTRAINT orders_customer_id_fkey FOREIGN KEY (customer_id) REFERENCES public.customers(id) ON DELETE SET NULL;

ALTER TABLE ONLY public.product_categories
    ADD CONSTRAINT product_categories_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;

ALTER TABLE ONLY public.product_categories
    ADD CONSTRAINT product_categories_parent_id_fkey FOREIGN KEY (parent_id) REFERENCES public.product_categories(id) ON DELETE SET NULL;

ALTER TABLE ONLY public.product_field_definitions
    ADD CONSTRAINT product_field_definitions_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;

ALTER TABLE ONLY public.product_field_values
    ADD CONSTRAINT product_field_values_field_definition_id_fkey FOREIGN KEY (field_definition_id) REFERENCES public.product_field_definitions(id) ON DELETE CASCADE;

ALTER TABLE ONLY public.product_field_values
    ADD CONSTRAINT product_field_values_product_id_fkey FOREIGN KEY (product_id) REFERENCES public.products(id) ON DELETE CASCADE;

ALTER TABLE ONLY public.product_variants
    ADD CONSTRAINT product_variants_product_id_fkey FOREIGN KEY (product_id) REFERENCES public.products(id) ON DELETE CASCADE;

ALTER TABLE ONLY public.products
    ADD CONSTRAINT products_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;

ALTER TABLE ONLY public.prompt_templates
    ADD CONSTRAINT prompt_templates_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;

ALTER TABLE ONLY public.system_logs
    ADD CONSTRAINT system_logs_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id) ON DELETE CASCADE;