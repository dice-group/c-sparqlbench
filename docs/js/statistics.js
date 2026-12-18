/**
 * Formatting helpers and metric definitions shared by all pages.
 * The metrics themselves are pre-computed by build_results_site.py.
 */

const STATUS = { SUCCESS: "SUCCESS", TIMEOUT: "TIMEOUT", FAILED: "FAILED" };

function escapeHtml(value) {
    return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
}

function formatSeconds(value) {
    if (value === null || value === undefined || Number.isNaN(value)) return "–";
    if (value >= 100) return `${value.toFixed(0)} s`;
    if (value >= 10) return `${value.toFixed(1)} s`;
    return `${value.toFixed(2)} s`;
}

function formatPercent(value) {
    return value === null || value === undefined ? "–" : `${value.toFixed(1)}%`;
}

function formatInteger(value) {
    return value === null || value === undefined ? "–" : value.toLocaleString("en-US");
}

function statusBadge(status) {
    const cls = { SUCCESS: "text-bg-success", TIMEOUT: "text-bg-warning", FAILED: "text-bg-danger" }[status];
    const label = { SUCCESS: "success", TIMEOUT: "timeout", FAILED: "error" }[status] ?? status;
    return `<span class="badge status-badge ${cls}">${label}</span>`;
}

function aggregateColumns(timeout) {
    const penalty = (p) => `Failed and timed-out queries are penalised with a runtime of ${timeout} s × ${p}.`;
    const time = (field, name, tooltip) => ({
        field,
        headerName: name,
        headerTooltip: tooltip,
        type: "numericColumn",
        valueFormatter: (p) => formatSeconds(p.value),
    });
    const pct = (field, name, tooltip) => ({
        field,
        headerName: name,
        headerTooltip: tooltip,
        type: "numericColumn",
        valueFormatter: (p) => formatPercent(p.value),
    });
    return [
        time("gmean2", "Geom. Mean (P=2)", `Geometric mean of all query runtimes. ${penalty(2)}`),
        time("gmean10", "Geom. Mean (P=10)", `Geometric mean of all query runtimes. ${penalty(10)}`),
        time("median2", "Median (P=2)", `Median of all query runtimes. ${penalty(2)}`),
        time("amean2", "Arith. Mean (P=2)", `Arithmetic mean of all query runtimes. ${penalty(2)}`),
        pct("failedPct", "Failed", "Percentage of queries that timed out or returned an error."),
        {
            field: "timeouts",
            headerName: "Timeouts",
            headerTooltip: `Number of queries that did not finish within ${timeout} s.`,
            type: "numericColumn",
        },
        {
            field: "errors",
            headerName: "Errors",
            headerTooltip: "Number of queries for which the triple store returned an error or a malformed result.",
            type: "numericColumn",
        },
        pct("under1sPct", "≤ 1s", "Percentage of all queries that succeeded in at most 1 second."),
        pct("between1and5sPct", "(1s, 5s]", "Percentage of all queries that succeeded in more than 1 and at most 5 seconds."),
        pct("over5sPct", "> 5s", "Percentage of all queries that succeeded in more than 5 seconds."),
    ];
}

function majorityResultSize(query, systemIds) {
    const counts = new Map();
    for (const id of systemIds) {
        const r = query.systems[id];
        if (r && r.status === STATUS.SUCCESS && r.results !== null) {
            counts.set(r.results, (counts.get(r.results) || 0) + 1);
        }
    }
    let best = null;
    let bestCount = 0;
    let tie = false;
    for (const [size, count] of counts) {
        if (count > bestCount) {
            best = size;
            bestCount = count;
            tie = false;
        } else if (count === bestCount) {
            tie = true;
        }
    }
    return { size: best, ambiguous: tie, distinct: counts.size };
}

function highlightSparql(text) {
    const keywords = new Set(
        ("PREFIX BASE SELECT CONSTRUCT DESCRIBE ASK WHERE FROM NAMED GRAPH OPTIONAL UNION MINUS FILTER BIND AS " +
            "VALUES SERVICE SILENT EXISTS NOT IN DISTINCT REDUCED ORDER BY ASC DESC GROUP HAVING LIMIT OFFSET UNDEF " +
            "INSERT DELETE DATA WITH USING LOAD CLEAR DROP CREATE ADD MOVE COPY INTO TO DEFAULT ALL").split(" ")
    );
    const token = /(<[^\s<>]*>)|("(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*')|([?$][A-Za-z0-9_]+)|(#[^\n]*)|([A-Za-z]+)/g;
    let html = "";
    let last = 0;
    for (const m of text.matchAll(token)) {
        html += escapeHtml(text.slice(last, m.index));
        const value = escapeHtml(m[0]);
        if (m[1]) html += `<span class="iri">${value}</span>`;
        else if (m[3]) html += `<span class="var">${value}</span>`;
        else if (m[4]) html += `<span class="iri">${value}</span>`;
        else if (m[5] && keywords.has(m[5].toUpperCase())) html += `<span class="kw">${value}</span>`;
        else html += value;
        last = m.index + m[0].length;
    }
    return html + escapeHtml(text.slice(last));
}

function downloadTsv(filename, header, rows) {
    const clean = (v) => String(v ?? "").replace(/[\t\r\n]+/g, " ");
    const tsv = [header, ...rows].map((r) => r.map(clean).join("\t")).join("\n");
    const blob = new Blob([tsv], { type: "text/tab-separated-values" });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = filename;
    link.click();
    URL.revokeObjectURL(link.href);
}
