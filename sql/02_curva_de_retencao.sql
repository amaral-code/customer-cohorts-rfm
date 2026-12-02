-- Pergunta: em média, que fração dos clientes e da receita sobra k meses depois da entrada?
-- Só entram as coortes que já tiveram tempo de chegar ao mês k (o último mês é nov/2026):
-- sem isso, a coorte de outubro/2026 puxaria o mês 12 para zero.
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
),
celulas AS (
    SELECT e.coorte_n, f.mes_n - e.coorte_n AS k,
           COUNT(DISTINCT f.account_id) AS clientes, SUM(f.amount) AS receita
    FROM faturas AS f
    JOIN entrada AS e USING (account_id)
    GROUP BY e.coorte_n, k
),
inicio AS (
    SELECT coorte_n, clientes AS clientes_0, receita AS receita_0
    FROM celulas
    WHERE k = 0
),
ultimo AS (
    SELECT MAX(mes_n) AS mes_n FROM faturas
),
meses AS (
    SELECT DISTINCT k FROM celulas
)
SELECT
    m.k,
    COUNT(*)                                                   AS coortes,
    1.0 * SUM(COALESCE(c.clientes, 0)) / SUM(i.clientes_0)     AS clientes,
    1.0 * SUM(COALESCE(c.receita, 0)) / SUM(i.receita_0)       AS receita
FROM meses AS m
JOIN inicio AS i
    ON i.coorte_n + m.k <= (SELECT mes_n FROM ultimo)
LEFT JOIN celulas AS c
    ON c.coorte_n = i.coorte_n AND c.k = m.k
GROUP BY m.k
ORDER BY m.k;
