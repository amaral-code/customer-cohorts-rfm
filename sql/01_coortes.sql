-- Pergunta: de cada coorte (mês da primeira fatura), quantos clientes e quanta receita
-- continuam k meses depois?
-- Uma linha por coorte e mês k. Retenção = clientes ÷ clientes do mês 0 da mesma coorte.
WITH faturas AS (
    SELECT
        account_id,
        amount,
        CAST(strftime('%Y', invoice_date) AS INTEGER) * 12
            + CAST(strftime('%m', invoice_date) AS INTEGER) AS mes_n
    FROM invoices
),
entrada AS (
    SELECT account_id, MIN(mes_n) AS coorte_n
    FROM faturas
    GROUP BY account_id
)
SELECT
    printf('%04d-%02d', (e.coorte_n - 1) / 12, (e.coorte_n - 1) % 12 + 1) AS coorte,
    f.mes_n - e.coorte_n                                                AS k,
    COUNT(DISTINCT f.account_id)                                        AS clientes,
    SUM(f.amount)                                                       AS receita
FROM faturas AS f
JOIN entrada AS e USING (account_id)
GROUP BY coorte, k
ORDER BY coorte, k;
