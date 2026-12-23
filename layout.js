// Shared navigation for the guide and the standalone Decision Room.
(() => {
  const room = document.body.classList.contains("decisions");
  const root = room ? "../" : "./";
  const pages = [
    ["overview", "Overview"],
    ["fixture", "Base fixture"],
    ["rules", "Rulebook", 16],
    ["teams", "Teams", 19],
    ["matchups", "Match-ups"],
    ["venues", "Grounds"],
    ["solver", "Algorithm lab"],
    ["source", "Source documents"],
    ["decisions", "Decision room"],
  ];
  const current = room ? "decisions" : "overview";
  const links = pages
    .map(([id, label, count], i) => {
      const board = id === "decisions";
      const href = board ? root + "decisions/" : (room ? "../" : "") + "#" + id;
      return `<a href="${href}" class="nav-link${board ? " decision-nav" : ""}${id === current ? " active" : ""}"
      data-view="${id}" data-title="${label}" ${id === current ? 'aria-current="page"' : ""}>
      <span class="nav-index">0${i}</span>${label}${count ? '<span class="nav-count">' + count + "</span>" : ""}</a>`;
    })
    .join("");
  const main = document.querySelector(".main-content");
  main.insertAdjacentHTML(
    "beforebegin",
    `
    <aside class="sidebar">
      <div class="brand-row">
        <a class="brand" href="${root}" aria-label="Fixture Lab home">
          <span class="brand-mark" aria-hidden="true"><i></i><i></i><i></i><i></i></span>
          <span><strong>FIXTURE</strong><small>LAB / AFL 27</small></span>
        </a>
        <button class="menu-button" aria-expanded="false" aria-controls="workspace">Menu</button>
      </div>
      <div class="side-label">WORKSPACE</div>
      <nav class="primary-nav" id="workspace" aria-label="Primary navigation">${links}</nav>
      <div class="sidebar-foot"><span class="live-dot"></span>SPECIFICATION MODE<span class="sidebar-version">v1.0</span></div>
    </aside>`,
  );
  main.insertAdjacentHTML(
    "afterbegin",
    `
    <header class="topbar">
      <div class="breadcrumb"><span>RUSTY'S AFL</span><b>/</b><span id="crumb-current">${room ? "DECISION ROOM" : "OVERVIEW"}</span></div>
      ${
        room
          ? '<a id="drafts" class="text-button" href="./?drafts">Drafts</a>'
          : `
      <label class="global-search">
        <span aria-hidden="true"></span>
        <input id="global-search" type="search" placeholder="Search guide" aria-label="Search this guide">
        <kbd>/</kbd>
      </label>
      <a class="source-link" href="docs/01-problem-overview.md" target="_blank" rel="noreferrer">SPEC SOURCE <span>↗</span></a>`
      }
    </header>`,
  );

  const bar = document.querySelector(".sidebar");
  const menu = bar.querySelector(".menu-button");
  function toggle(open) {
    bar.classList.toggle("expanded", open);
    menu.setAttribute("aria-expanded", String(open));
    menu.textContent = open ? "Close" : "Menu";
  }
  menu.addEventListener("click", () =>
    toggle(!bar.classList.contains("expanded")),
  );
  document.addEventListener("click", (event) => {
    if (!menu.contains(event.target)) toggle(false);
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && bar.classList.contains("expanded")) {
      toggle(false);
      menu.focus();
    }
  });
})();
