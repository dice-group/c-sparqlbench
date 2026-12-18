/**
 * Static results website for C-SPARQLBench.
 * Pages (hash routes):
 *   #/                     aggregate metrics per triple store
 *   #/comparison[?cat=X]   per-query runtimes of all triple stores
 *   #/details/<system>     per-query results of one triple store
 */

const DATA = window.BENCHMARK_DATA;
const SYSTEMS = DATA.systems;
const SYSTEM_IDS = SYSTEMS.map((s) => s.id);
const QUERIES = DATA.queries;
const QUERY_BY_ID = Object.fromEntries(QUERIES.map((q) => [q.id, q]));
const CATEGORIES = Object.keys(DATA.aggregates).filter((c) => c !== "All");
const TIMEOUT = DATA.benchmark.timeout;

const grids = {};
let queryModal;

function systemLabel(system) {
    return system.version ? `${system.name} ${system.version}` : system.name;
}

function gridTheme() {
    const dark = document.documentElement.getAttribute("data-bs-theme") === "dark";
    return agGrid.themeBalham.withPart(dark ? agGrid.colorSchemeDark : agGrid.colorSchemeLight);
}

function createGrid(key, elementId, options) {
    if (grids[key]) return grids[key];
    grids[key] = agGrid.createGrid(document.getElementById(elementId), {
        theme: gridTheme(),
        tooltipShowDelay: 300,
        enableCellTextSelection: true,
        defaultColDef: { sortable: true, resizable: true, filter: true },
        ...options,
    });
    return grids[key];
}

function fillCategorySelect(select, withCounts = true) {
    const count = (c) => QUERIES.filter((q) => c === "All" || q.category === c).length;
    select.innerHTML = ["All", ...CATEGORIES]
        .map((c) => {
            const label = c === "All" ? "All categories" : c;
            return `<option value="${escapeHtml(c)}">${escapeHtml(label)}${withCounts ? ` (${count(c)})` : ""}</option>`;
        })
        .join("");
}

function openQuery(queryId) {
    const q = QUERY_BY_ID[queryId];
    if (!q) return;
    document.getElementById("query-modal-title").textContent = q.id;
    document.getElementById("query-modal-meta").innerHTML =
        `<strong>Category:</strong> ${escapeHtml(q.category)}${q.subcategory ? ` / ${escapeHtml(q.subcategory)}` : ""}` +
        ` &nbsp;·&nbsp; <strong>Query form:</strong> ${escapeHtml(q.type)}` +
        (q.source ? ` &nbsp;·&nbsp; <strong>File:</strong> <code>${escapeHtml(q.source)}</code>` : "");
    document.getElementById("query-modal-text").innerHTML = q.query
        ? highlightSparql(q.query)
        : "<em>Query text not available.</em>";
    document.getElementById("query-modal-results").innerHTML = SYSTEMS.map((s) => {
        const r = q.systems[s.id];
        if (!r) return `<tr><td>${escapeHtml(systemLabel(s))}</td><td colspan="4">–</td></tr>`;
        return `<tr>
            <td>${escapeHtml(systemLabel(s))}</td>
            <td>${formatSeconds(r.runtime)}</td>
            <td>${formatInteger(r.results)}</td>
            <td>${statusBadge(r.status)}</td>
            <td><div class="error-text">${escapeHtml(r.error)}</div></td>
        </tr>`;
    }).join("");
    queryModal.show();
}

/* ------------------------------------------------------------------ */
/* Overview                                                            */
/* ------------------------------------------------------------------ */

function overviewRows(category) {
    return SYSTEMS.map((s) => ({ system: s.id, name: systemLabel(s), ...DATA.aggregates[category][s.id] }));
}

function renderOverview() {
    const select = document.getElementById("overview-category");
    const category = select.value || "All";
    const columns = [
        { field: "name", headerName: "System", pinned: "left", minWidth: 110, headerTooltip: "Triple store" },
        ...aggregateColumns(TIMEOUT),
    ];
    const grid = createGrid("overview", "overview-grid", {
        columnDefs: columns,
        domLayout: "autoHeight",
        defaultColDef: { sortable: true, resizable: true, filter: true, wrapHeaderText: true, autoHeaderHeight: true },
        autoSizeStrategy: { type: "fitGridWidth", defaultMinWidth: 90 },
        onRowClicked: (e) => (location.hash = `#/details/${e.data.system}`),
    });
    grid.setGridOption("rowData", overviewRows(category));
    grid.applyColumnState({ state: [{ colId: "gmean2", sort: "asc" }], defaultState: { sort: null } });

    const n = QUERIES.filter((q) => category === "All" || q.category === category).length;
    document.getElementById("overview-subtitle").textContent =
        `${category === "All" ? "All categories" : category}: ${n} queries, timeout ${TIMEOUT} s`;
    document.getElementById("overview-compare").href =
        category === "All" ? "#/comparison" : `#/comparison?cat=${encodeURIComponent(category)}`;

    renderCategoryTable();
}

function renderCategoryTable() {
    const rows = ["All", ...CATEGORIES].map((c) => {
        const row = { category: c, queries: DATA.aggregates[c][SYSTEM_IDS[0]]?.queries ?? 0 };
        for (const id of SYSTEM_IDS) row[id] = DATA.aggregates[c][id];
        return row;
    });
    const columns = [
        { field: "category", headerName: "Category", pinned: "left", minWidth: 150 },
        { field: "queries", headerName: "Queries", type: "numericColumn", maxWidth: 110 },
        ...SYSTEMS.map((s) => ({
            colId: s.id,
            headerName: systemLabel(s),
            headerTooltip: `Successful queries / total and geometric mean runtime (P=2) for ${s.name}`,
            valueGetter: (p) => p.data[s.id]?.gmean2,
            cellRenderer: (p) => {
                const a = p.data[s.id];
                if (!a) return "–";
                return `${a.success}/${a.queries} <span class="text-body-secondary">·</span> ${formatSeconds(a.gmean2)}`;
            },
            cellClass: (p) => {
                const values = SYSTEM_IDS.map((id) => p.data[id]?.gmean2).filter((v) => v !== undefined);
                return p.data[s.id] && p.data[s.id].gmean2 === Math.min(...values) ? "cell-best" : "";
            },
        })),
    ];
    const grid = createGrid("categories", "category-grid", {
        columnDefs: columns,
        domLayout: "autoHeight",
        autoSizeStrategy: { type: "fitGridWidth", defaultMinWidth: 120 },
        onRowClicked: (e) =>
            (location.hash = e.data.category === "All" ? "#/comparison" : `#/comparison?cat=${encodeURIComponent(e.data.category)}`),
    });
    grid.setGridOption("rowData", rows);
}

function downloadOverview() {
    const category = document.getElementById("overview-category").value || "All";
    const fields = ["queries", "success", "timeouts", "errors", "failedPct", "gmean2", "gmean10", "median2", "amean2",
        "under1sPct", "between1and5sPct", "over5sPct"];
    const rows = overviewRows(category).map((r) => [r.name, ...fields.map((f) => (typeof r[f] === "number" ? +r[f].toFixed(3) : r[f]))]);
    downloadTsv(`c-sparqlbench-aggregate-${category}.tsv`, ["system", ...fields], rows);
}

function downloadCategories() {
    const header = ["category", "queries"];
    for (const s of SYSTEMS) header.push(`${s.name} success`, `${s.name} gmean2`);
    const rows = ["All", ...CATEGORIES].map((c) => {
        const row = [c, DATA.aggregates[c][SYSTEM_IDS[0]]?.queries ?? 0];
        for (const id of SYSTEM_IDS) row.push(DATA.aggregates[c][id]?.success, +DATA.aggregates[c][id]?.gmean2.toFixed(3));
        return row;
    });
    downloadTsv("c-sparqlbench-categories.tsv", header, rows);
}

/* ------------------------------------------------------------------ */
/* Comparison                                                          */
/* ------------------------------------------------------------------ */

function comparisonRows() {
    return QUERIES.map((q) => {
        const successes = SYSTEM_IDS.map((id) => q.systems[id]).filter((r) => r && r.status === STATUS.SUCCESS);
        const best = successes.length ? Math.min(...successes.map((r) => r.runtime)) : null;
        const majority = majorityResultSize(q, SYSTEM_IDS);
        return { query: q, id: q.id, category: q.category, type: q.type, best, majority };
    });
}

function runtimeColumn(system) {
    return {
        colId: system.id,
        headerName: systemLabel(system),
        minWidth: 110,
        type: "numericColumn",
        filter: "agNumberColumnFilter",
        valueGetter: (p) => {
            const r = p.data.query.systems[system.id];
            if (!r) return null;
            // Sort failed and timed-out queries after all successful ones.
            return r.status === STATUS.SUCCESS ? r.runtime : TIMEOUT * (r.status === STATUS.TIMEOUT ? 2 : 3);
        },
        tooltipValueGetter: (p) => {
            const r = p.data.query.systems[system.id];
            return r && r.error ? r.error : null;
        },
        cellRenderer: (p) => {
            const r = p.data.query.systems[system.id];
            if (!r) return "–";
            if (r.status === STATUS.TIMEOUT) return `<div class="runtime-cell">timeout<div class="result-size">&gt; ${TIMEOUT} s</div></div>`;
            if (r.status === STATUS.FAILED) return `<div class="runtime-cell">error<div class="result-size">${formatSeconds(r.runtime)}</div></div>`;
            const m = p.data.majority;
            const warn = m.distinct > 1 && (m.ambiguous || r.results !== m.size)
                ? ' <i class="bi bi-exclamation-triangle-fill text-warning" title="Result size differs from the majority"></i>'
                : "";
            return `<div class="runtime-cell">${formatSeconds(r.runtime)}<div class="result-size">${formatInteger(r.results)} ${r.results === 1 ? "result" : "results"}${warn}</div></div>`;
        },
        cellClass: (p) => {
            const r = p.data.query.systems[system.id];
            if (!r) return "";
            if (r.status === STATUS.TIMEOUT) return "cell-timeout";
            if (r.status === STATUS.FAILED) return "cell-failed";
            return r.runtime === p.data.best ? "cell-best" : "";
        },
    };
}

function comparisonFilterPasses(node) {
    const category = document.getElementById("comparison-category").value;
    const status = document.getElementById("comparison-status").value;
    const row = node.data;
    if (category !== "All" && row.category !== category) return false;
    const results = SYSTEM_IDS.map((id) => row.query.systems[id]).filter(Boolean);
    if (status === "anyFailed") return results.some((r) => r.status !== STATUS.SUCCESS);
    if (status === "allSuccess") return results.every((r) => r.status === STATUS.SUCCESS);
    if (status === "resultMismatch") return row.majority.distinct > 1;
    return true;
}

function updateComparisonCount() {
    const grid = grids.comparison;
    if (grid) document.getElementById("comparison-count").textContent = `${grid.getDisplayedRowCount()} of ${QUERIES.length} queries`;
}

function renderComparison(params) {
    const select = document.getElementById("comparison-category");
    const cat = params.get("cat");
    select.value = cat && CATEGORIES.includes(cat) ? cat : "All";

    const grid = createGrid("comparison", "comparison-grid", {
        rowHeight: 44,
        columnDefs: [
            {
                field: "id",
                headerName: "Query",
                pinned: "left",
                minWidth: 170,
                cellClass: "fw-semibold",
                tooltipValueGetter: () => "Click to show the SPARQL query",
            },
            { field: "category", headerName: "Category", minWidth: 120 },
            { field: "type", headerName: "Form", maxWidth: 110 },
            ...SYSTEMS.map(runtimeColumn),
        ],
        rowData: comparisonRows(),
        autoSizeStrategy: { type: "fitGridWidth", defaultMinWidth: 100 },
        isExternalFilterPresent: () => true,
        doesExternalFilterPass: comparisonFilterPasses,
        onRowClicked: (e) => openQuery(e.data.id),
        onModelUpdated: updateComparisonCount,
    });
    grid.onFilterChanged();
}

function downloadComparison() {
    const header = ["query_id", "category", "query_type"];
    for (const s of SYSTEMS) header.push(`${s.name} runtime_s`, `${s.name} results`, `${s.name} status`);
    const rows = [];
    grids.comparison.forEachNodeAfterFilterAndSort((node) => {
        const q = node.data.query;
        const row = [q.id, q.category, q.type];
        for (const id of SYSTEM_IDS) {
            const r = q.systems[id] || {};
            row.push(r.runtime, r.results, r.status);
        }
        rows.push(row);
    });
    downloadTsv("c-sparqlbench-per-query.tsv", header, rows);
}

/* ------------------------------------------------------------------ */
/* Details                                                             */
/* ------------------------------------------------------------------ */

let detailsSystem = null;

function renderDetails(systemId) {
    detailsSystem = SYSTEMS.find((s) => s.id === systemId);
    if (!detailsSystem) {
        location.hash = "#/";
        return;
    }
    document.getElementById("page-title").textContent = `${systemLabel(detailsSystem)} – per-query results`;
    const a = DATA.aggregates.All[systemId];
    document.getElementById("details-summary").innerHTML =
        `${a.success} successful &nbsp;·&nbsp; ${a.timeouts} timeouts &nbsp;·&nbsp; ${a.errors} errors` +
        ` &nbsp;·&nbsp; geom. mean (P=2) ${formatSeconds(a.gmean2)}`;

    const rows = QUERIES.filter((q) => q.systems[systemId]).map((q) => ({ id: q.id, category: q.category,
        subcategory: q.subcategory, type: q.type, ...q.systems[systemId] }));

    const grid = createGrid("details", "details-grid", {
        columnDefs: [
            { field: "id", headerName: "Query", pinned: "left", minWidth: 170, cellClass: "fw-semibold" },
            { field: "category", headerName: "Category", minWidth: 120 },
            { field: "subcategory", headerName: "Subcategory", minWidth: 120 },
            { field: "type", headerName: "Form", maxWidth: 110 },
            { field: "runtime", headerName: "Runtime", type: "numericColumn", filter: "agNumberColumnFilter",
                valueFormatter: (p) => formatSeconds(p.value) },
            { field: "results", headerName: "Results", type: "numericColumn", filter: "agNumberColumnFilter",
                valueFormatter: (p) => formatInteger(p.value) },
            { field: "status", headerName: "Status", maxWidth: 120, cellRenderer: (p) => statusBadge(p.value),
                cellClass: (p) => (p.value === STATUS.TIMEOUT ? "cell-timeout" : p.value === STATUS.FAILED ? "cell-failed" : "") },
            { field: "error", headerName: "Error", minWidth: 250, flex: 2, tooltipField: "error" },
        ],
        autoSizeStrategy: { type: "fitGridWidth", defaultMinWidth: 100 },
        isExternalFilterPresent: () => true,
        doesExternalFilterPass: (node) => {
            const c = document.getElementById("details-category").value;
            return c === "All" || node.data.category === c;
        },
        onRowClicked: (e) => openQuery(e.data.id),
    });
    grid.setGridOption("rowData", rows);
}

function downloadDetails() {
    const fields = ["id", "category", "subcategory", "type", "runtime", "results", "status", "error"];
    const rows = [];
    grids.details.forEachNodeAfterFilterAndSort((node) => rows.push(fields.map((f) => node.data[f])));
    downloadTsv(`c-sparqlbench-${detailsSystem.id}.tsv`, fields, rows);
}

/* ------------------------------------------------------------------ */
/* Routing, theme and static content                                   */
/* ------------------------------------------------------------------ */

function showPage(name) {
    for (const page of document.querySelectorAll(".page")) page.classList.toggle("d-none", page.id !== `page-${name}`);
}

function route() {
    const hash = location.hash.replace(/^#/, "") || "/";
    const [path, query] = hash.split("?");
    const params = new URLSearchParams(query || "");
    const parts = path.split("/").filter(Boolean);
    queryModal?.hide();

    if (parts[0] === "comparison") {
        showPage("comparison");
        document.getElementById("page-title").textContent = `${DATA.benchmark.name} – results per query`;
        renderComparison(params);
    } else if (parts[0] === "details" && parts[1]) {
        showPage("details");
        renderDetails(decodeURIComponent(parts[1]));
    } else {
        showPage("overview");
        document.getElementById("page-title").textContent = `${DATA.benchmark.name} – triple store evaluation`;
        renderOverview();
    }
    window.scrollTo(0, 0);
}

function applyTheme(theme) {
    document.documentElement.setAttribute("data-bs-theme", theme);
    document.getElementById("theme-icon").className = theme === "dark" ? "bi bi-sun-fill" : "bi bi-moon-fill";
    for (const grid of Object.values(grids)) grid.setGridOption("theme", gridTheme());
}

function renderStaticContent() {
    const b = DATA.benchmark;
    document.getElementById("setup-info").innerHTML = `
        <div class="row g-2">
            <div class="col-md-6"><strong>Dataset:</strong> ${escapeHtml(b.dataset)}</div>
            <div class="col-md-6"><strong>Hardware:</strong> ${escapeHtml(b.hardware)}</div>
            <div class="col-md-6"><strong>Execution:</strong> ${escapeHtml(b.client)}</div>
            <div class="col-md-6"><strong>Timeout:</strong> ${b.timeout} s per query &nbsp;·&nbsp;
                <strong>Queries:</strong> ${QUERIES.length} in ${CATEGORIES.length} categories</div>
            <div class="col-12 text-body-secondary">Runtimes are measured end-to-end on the client and include
                result transfer and a constant client start-up overhead of about one second.</div>
        </div>`;
    document.getElementById("resources-menu").innerHTML = `
        <li><a class="dropdown-item" target="_blank" href="${escapeHtml(b.repository)}"><i class="bi bi-github me-1"></i>C-SPARQLBench on GitHub</a></li>
        <li><a class="dropdown-item" href="data/query-results.csv" download><i class="bi bi-filetype-csv me-1"></i>Per-query results (CSV)</a></li>
        <li><a class="dropdown-item" href="data/aggregate-results.csv" download><i class="bi bi-filetype-csv me-1"></i>Aggregate results (CSV)</a></li>`;
    document.getElementById("footer").innerHTML =
        `Generated on ${escapeHtml(DATA.generated)} from the CSV results in <code>RESULTS/jena_benchmark</code>.`;
}

document.addEventListener("DOMContentLoaded", () => {
    queryModal = new bootstrap.Modal(document.getElementById("query-modal"));
    renderStaticContent();
    for (const id of ["overview-category", "comparison-category", "details-category"]) {
        fillCategorySelect(document.getElementById(id));
    }

    document.getElementById("overview-category").addEventListener("change", renderOverview);
    document.getElementById("overview-download").addEventListener("click", downloadOverview);
    document.getElementById("category-download").addEventListener("click", downloadCategories);
    document.getElementById("comparison-download").addEventListener("click", downloadComparison);
    document.getElementById("details-download").addEventListener("click", downloadDetails);
    document.getElementById("comparison-category").addEventListener("change", () => grids.comparison.onFilterChanged());
    document.getElementById("comparison-status").addEventListener("change", () => grids.comparison.onFilterChanged());
    document.getElementById("details-category").addEventListener("change", () => grids.details.onFilterChanged());
    document.getElementById("comparison-search").addEventListener("input", (e) =>
        grids.comparison.setGridOption("quickFilterText", e.target.value));
    document.getElementById("details-search").addEventListener("input", (e) =>
        grids.details.setGridOption("quickFilterText", e.target.value));
    document.getElementById("query-copy").addEventListener("click", () => {
        navigator.clipboard?.writeText(document.getElementById("query-modal-text").textContent);
    });

    const saved = localStorage.getItem("theme");
    applyTheme(saved || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));
    document.getElementById("theme-toggle").addEventListener("click", () => {
        const next = document.documentElement.getAttribute("data-bs-theme") === "dark" ? "light" : "dark";
        localStorage.setItem("theme", next);
        applyTheme(next);
    });

    window.addEventListener("hashchange", route);
    route();
});
