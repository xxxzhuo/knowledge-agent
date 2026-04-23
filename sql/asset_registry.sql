-- Enable required extensions
create extension if not exists "uuid-ossp";
create extension if not exists pgcrypto;

create table if not exists product_registry (
    product_id uuid primary key default gen_random_uuid(),
    vendor_name text not null,
    series_name text,
    product_name text not null,
    category text,
    first_seen_at timestamptz default now(),
    last_updated_at timestamptz default now(),
    status text,
    unique (vendor_name, product_name)
);

create table if not exists ingest_batch_registry (
    batch_id uuid primary key default gen_random_uuid(),
    batch_name text,
    source_path text,
    total_files int,
    success_count int,
    failure_count int,
    start_time timestamptz default now(),
    end_time timestamptz default now()
);

create table if not exists document_registry (
    document_id uuid primary key default gen_random_uuid(),
    product_id uuid references product_registry(product_id),
    document_type text,
    version text,
    file_name text,
    file_extension text,
    storage_path text,
    file_size_bytes bigint,
    file_hash_sha256 text,
    file_hash_md5 text,
    page_count int,
    mime_type text,
    language text,
    ingest_batch_id uuid references ingest_batch_registry(batch_id),
    ingest_time timestamptz default now(),
    is_active boolean default true,
    producer text,
    creator text,
    pdf_version text,
    pdf_creation_time timestamptz,
    pdf_mod_time timestamptz,
    img_width int,
    img_height int,
    img_color_mode text,
    img_dpi int,
    doc_author text,
    doc_word_count int,
    doc_page_count int,
    constraint document_registry_natural_key unique (product_id, document_type, version, file_hash_sha256)
);

create index if not exists idx_document_registry_product on document_registry(product_id);
create index if not exists idx_document_registry_hash on document_registry(file_hash_sha256);
create index if not exists idx_document_registry_active on document_registry(product_id, document_type, version) where is_active;

create table if not exists file_audit_log (
    log_id uuid primary key default gen_random_uuid(),
    document_id uuid references document_registry(document_id),
    event_type text,
    event_time timestamptz default now(),
    operator text,
    message text
);

create or replace view document_latest_version as
select distinct on (product_id, document_type)
    document_id,
    product_id,
    document_type,
    version,
    file_name,
    file_extension,
    storage_path,
    file_size_bytes,
    file_hash_sha256,
    ingest_time
from document_registry
where is_active = true
order by product_id, document_type, version desc, ingest_time desc;
