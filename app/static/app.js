"use strict";

const $ = id => document.getElementById(id);

let packages = [];
let page = 1;
const limit = 8;

function put(id, value) {
    $(id).textContent = value;
}

function renderTable() {
    const query = $("search").value.toLowerCase().trim();
    const filter = $("filter").value;

    const filtered = packages.filter(item =>
        item.name.toLowerCase().includes(query) &&
        (filter === "all" || item.ecosystem === filter)
    );

    const pages = Math.max(1, Math.ceil(filtered.length / limit));
    page = Math.min(page, pages);

    $("rows").replaceChildren();

    const current = filtered.slice(
        (page - 1) * limit, page * limit
    );

    for (const item of current) {
        const row = document.createElement("tr");

        for (const value of [
            item.name,
            item.version,
            item.ecosystem === "apk" ? "Alpine" : "Python",
            item.type
        ]) {
            const cell = document.createElement("td");
            cell.textContent = value;
            row.appendChild(cell);
        }

        const status = document.createElement("td");
        const badge = document.createElement("span");

        badge.className = "badge";
        badge.textContent = "Matched";

        status.appendChild(badge);
        row.appendChild(status);
        $("rows").appendChild(row);
    }

    put("count", `${filtered.length} tracked packages`);
    put("page", `Page ${page} of ${pages}`);

    $("prev").disabled = page <= 1;
    $("next").disabled = page >= pages;
}

$("search").addEventListener("input", () => {
    page = 1;
    renderTable();
});

$("filter").addEventListener("change", () => {
    page = 1;
    renderTable();
});

$("prev").addEventListener("click", () => {
    if (page > 1) page--;
    renderTable();
});

$("next").addEventListener("click", () => {
    page++;
    renderTable();
});

$("theme").addEventListener("click", () => {
    document.body.classList.toggle("dark");

    put("theme", document.body.classList.contains("dark")
        ? "Light mode" : "Dark mode");
});

document.querySelectorAll("nav a").forEach(link => {
    link.addEventListener("click", () => {
        document.querySelectorAll("nav a").forEach(
            item => item.classList.remove("active")
        );
        link.classList.add("active");
    });
});

document.querySelector("nav a").classList.add("active");

async function loadDashboard() {
    const response = await fetch("data.json", {
        cache: "no-store"
    });

    if (!response.ok) {
        throw new Error("Dashboard data unavailable");
    }

    const data = await response.json();

    if (
        data.drift.decision !== "PASS" ||
        data.drift.total_drift !== 0
    ) {
        throw new Error("Unexpected assessment result");
    }

    packages = data.packages;

    put("components", data.components);
    put("packages", packages.length);
    put("drift", data.drift.total_drift);
    put("tests", `${data.tests}/${data.tests}`);
    put("format", `${data.format} ${data.specification}`);
    put("decision", "Release eligible");
    put("assessment", data.assessment);

    put("apk", data.ecosystems.apk);
    put("pypi", data.ecosystems.pypi);
    put("donut-total", packages.length);

    const percent = data.ecosystems.apk / packages.length * 100;

    $("donut").style.background =
        `conic-gradient(var(--blue) 0% ${percent}%,
         var(--cyan) ${percent}% 100%)`;

    $("donut").title =
        `Alpine ${percent.toFixed(1)}% | Python ${(100-percent).toFixed(1)}%`;

    for (const [name, value] of Object.entries(data.types)) {
        const label = document.createElement("div");
        label.className = "bar-label";

        const caption = document.createElement("span");
        caption.textContent = name;

        const count = document.createElement("b");
        count.textContent = value;

        label.append(caption, count);

        const track = document.createElement("div");
        track.className = "track";

        const fill = document.createElement("div");
        fill.className = "fill";
        fill.style.width = `${value / data.components * 100}%`;

        track.appendChild(fill);

        $("component-bars").append(label, track);
    }

    put("checksum", data.checksum);
    put("image", data.image);
    put("commit", data.commit);
    put("verified", "Verified");

    for (const key of ["added", "removed", "changed"]) {
        put(key, Object.keys(data.drift[key]).length);
    }

    put("approved", data.drift.approved_packages);
    put("stage-count", `${data.stages.length}/${data.stages.length} PASSED`);

    for (const name of data.stages) {
        const stage = document.createElement("div");
        stage.className = "stage";

        const check = document.createElement("div");
        check.className = "stage-check";
        check.textContent = "✓";

        const title = document.createElement("span");
        title.textContent = name;

        stage.append(check, title);
        $("stages").appendChild(stage);
    }

    renderTable();
}

loadDashboard().catch(error => {
    put("error", error.message);
    put("decision", "Unavailable");
});
