-- RNF05: usuário do agente com acesso somente de leitura à Gold.
-- RNF06: tabela de registro das perguntas e respostas do agente.
-- Executar como administrador: psql -v senha="$AGENTE_DB_PASSWORD" -f sql/sprint3/01_agente_leitor.sql
-- Idempotente: pode ser executado mais de uma vez.

\set ON_ERROR_STOP on

\o /dev/null
select set_config('olist.senha_agente', :'senha', false);
\o

do $$
begin
    if not exists (select 1 from pg_roles where rolname = 'agente_leitor') then
        execute format('create role agente_leitor login password %L', current_setting('olist.senha_agente'));
    else
        execute format('alter role agente_leitor password %L', current_setting('olist.senha_agente'));
    end if;
end $$;

-- Limites de segurança: consultas longas são interrompidas.
alter role agente_leitor set statement_timeout = '30s';

-- Nenhum acesso por padrão.
revoke all on database olist from public;
revoke all on schema public from public;
grant connect on database olist to agente_leitor;

-- Leitura na Gold, inclusive das tabelas que o dbt recriar no futuro.
grant usage on schema gold to agente_leitor;
grant select on all tables in schema gold to agente_leitor;
alter default privileges for role current_user in schema gold grant select on tables to agente_leitor;

-- Registro do agente (RNF06): o agente só insere; não lê nem altera o histórico.
create table if not exists audit.agente_log (
    id               bigserial primary key,
    criado_em        timestamptz not null default now(),
    execucao         text,
    pergunta         text not null,
    com_definicoes   boolean not null,
    consultas_sql    jsonb,
    resposta         text,
    segundos         numeric(8, 2),
    tokens_entrada   integer,
    tokens_saida     integer,
    erro             text
);
grant usage on schema audit to agente_leitor;
grant insert on audit.agente_log to agente_leitor;
grant usage on sequence audit.agente_log_id_seq to agente_leitor;
