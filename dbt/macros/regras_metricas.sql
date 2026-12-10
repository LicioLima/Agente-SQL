{#
  Regras oficiais das métricas, escritas uma vez só. Todos os modelos da Gold usam estes macros,
  então mudar uma regra aqui muda todas as métricas de forma consistente.
#}

{# Pedido válido: não cancelado nem indisponível (regra D da Sprint 1). #}
{% macro pedido_valido(status) -%}
    ({{ status }} not in ('canceled', 'unavailable'))
{%- endmacro %}

{# Atraso: entregue ao cliente depois da data estimada. Só faz sentido para pedidos entregues. #}
{% macro entregue_com_atraso(entregue_em, data_estimada) -%}
    ({{ entregue_em }}::date > {{ data_estimada }})
{%- endmacro %}
