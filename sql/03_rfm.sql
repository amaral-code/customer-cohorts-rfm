-- Pergunta: no corte (:corte, ex. '2026-11-30'), qual é o R, o F e o M de cada cliente ativo,
-- e ele tem sinal de risco?
-- Compra = negócio ganho (novo ou expansão): numa assinatura a fatura chega todo mês para todos.
-- Notas de R e M em tercis (NTILE); empate desempata pelo id, como no pandas.
-- Sinal de risco: 3 ou mais chamados ou 1 fatura paga com atraso nos 180 dias até o corte.
WITH ativos AS (
    SELECT account_id, SUM(amount) AS mrr
    FROM invoices
    WHERE strftime('%Y-%m', invoice_date) = strftime('%Y-%m', :corte)
    GROUP BY account_id
),
compras AS (
    SELECT account_id,
           CAST(julianday(:corte) - julianday(MAX(closed_date)) AS INTEGER) AS dias_desde_compra,
           COUNT(*) AS compras
    FROM opportunities
    WHERE stage = 'Fechada Ganha' AND closed_date <= :corte
    GROUP BY account_id
),
chamados AS (
    SELECT account_id, COUNT(*) AS chamados_6m
    FROM tickets
    WHERE julianday(opened_at) <= julianday(:corte) + 1
      AND julianday(opened_at) > julianday(:corte) - 180
    GROUP BY account_id
),
atrasos AS (
    SELECT account_id, SUM(status = 'paga_com_atraso') AS atrasos_6m
    FROM invoices
    WHERE invoice_date <= :corte
      AND julianday(invoice_date) > julianday(:corte) - 180
    GROUP BY account_id
),
notas AS (
    SELECT
        a.account_id, a.mrr, c.dias_desde_compra, c.compras,
        NTILE(3) OVER (ORDER BY -c.dias_desde_compra, a.account_id) AS nota_r,
        MIN(c.compras, 3)                                           AS nota_f,
        NTILE(3) OVER (ORDER BY a.mrr, a.account_id)                AS nota_m,
        COALESCE(ch.chamados_6m, 0)                                 AS chamados_6m,
        COALESCE(at.atrasos_6m, 0)                                  AS atrasos_6m
    FROM ativos AS a
    JOIN compras AS c USING (account_id)
    LEFT JOIN chamados AS ch USING (account_id)
    LEFT JOIN atrasos AS at USING (account_id)
)
SELECT
    *,
    (chamados_6m >= 3 OR atrasos_6m >= 1) AS sinal_de_risco,
    CASE
        WHEN nota_r + nota_f + nota_m >= 8         THEN 'Campeões'
        WHEN nota_m = 3 AND nota_r = 1             THEN 'Alto valor parado'
        WHEN nota_r = 3 AND nota_f = 1             THEN 'Promissores'
        WHEN nota_r + nota_f + nota_m >= 6         THEN 'Leais'
        ELSE 'Hibernando'
    END AS segmento_rfm
FROM notas
ORDER BY account_id;
