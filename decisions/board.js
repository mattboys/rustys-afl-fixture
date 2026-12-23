import { topics } from "./topics.js";

const $ = (selector) => document.querySelector(selector);
const escape = (text) =>
  String(text)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
const path = (t) => "./?topic=" + encodeURIComponent(t.id);
const url = (t) => new URL(path(t), location.href).href;
const prefix = "fixture-lab:draft:";
const params = new URLSearchParams(location.search);
const drafts = new Map();
let all,
  log,
  storageAvailable = true;

// Discard fragments and session state from old sign-in links.
if (location.hash)
  history.replaceState(null, "", location.pathname + location.search);
try {
  sessionStorage.removeItem("fixture-lab-session");
} catch {}

function notify(text) {
  $("#message").textContent = text;
}

function loadDrafts() {
  drafts.clear();
  for (const t of all) {
    try {
      const d = JSON.parse(localStorage.getItem(prefix + t.id));
      if (typeof d?.text === "string" && d.text.trim()) drafts.set(t.id, d);
    } catch {
      storageAvailable = false;
    }
  }
  updateCount();
}

function updateCount() {
  $("#drafts").textContent = "Drafts (" + drafts.size + ")";
}

function format(t) {
  const { name, text } = drafts.get(t.id);
  return [
    "Fixture feedback" + (name ? " — " + name : ""),
    "Topic: " + t.title,
    "Question: " + t.question,
    url(t),
    "",
    text.trim(),
  ].join("\n");
}

async function deliver(text, share = false) {
  $("#manual").hidden = true;
  notify("");
  if (share && navigator.share) {
    try {
      await navigator.share({ title: "Fixture feedback", text });
      return;
    } catch (error) {
      if (error.name === "AbortError") return;
    }
  }
  try {
    await navigator.clipboard.writeText(text);
    notify("Copied. Paste into a message or this chat.");
  } catch {
    $("#manual").hidden = false;
    const field = $("#manual textarea");
    field.value = text;
    field.select();
    field.scrollIntoView({ block: "center" });
  }
}

function controls() {
  return `<div class="tools">
    ${navigator.share ? '<button class="primary-button" id="share">Share feedback</button>' : ""}
    <button id="copy" class="${navigator.share ? "secondary" : "primary-button"}">Copy feedback</button></div>`;
}
function wireControls(selected) {
  const text = () => selected().map(format).join("\n\n———\n\n");
  if ($("#share")) $("#share").onclick = () => deliver(text(), true);
  $("#copy").onclick = () => deliver(text());
  return () => {
    $("#manual").hidden = true;
    $("#copy").disabled = !selected().length;
    if ($("#share")) $("#share").disabled = $("#copy").disabled;
  };
}

function decisions(t) {
  return log.filter((d) => d.topic === t.id);
}

function home() {
  $("#content").innerHTML =
    `<div class="page-heading"><div class="eyebrow"><span class="eyebrow-rule"></span>08 / FEEDBACK</div>
    <h1>Decision room</h1><p>Choose a question, then share your suggestion or save several drafts to send together.</p></div>
    ${drafts.size ? '<a class="primary-button review" href="./?drafts">Review and share drafts (' + drafts.size + ") →</a>" : ""}
    <div class="topic-toolbar"><span id="total" class="coverage-count"></span>
    <label class="inline-search"><input type="search" aria-label="Search topics" placeholder="Find a club, round or question…" id="search"></label></div>
    <div id="groups"></div>`;
  function filter() {
    const query = $("#search").value.trim().toLowerCase();
    const groups = new Map();
    for (const t of all) {
      if (
        ![t.group, t.title, t.question, t.context]
          .join(" ")
          .toLowerCase()
          .includes(query)
      )
        continue;
      if (!groups.has(t.group)) groups.set(t.group, []);
      const subtitle = ["Blocking the season", "Decisions needed"].includes(
        t.group,
      )
        ? t.question
        : "";
      const status = decisions(t).at(-1)?.status;
      const info = [subtitle, status].filter(Boolean).join(" · ");
      groups
        .get(t.group)
        .push(
          `<a class="item" href="${path(t)}"><div><strong>${escape(t.title)}</strong><small>${escape(info)}</small></div>${drafts.has(t.id) ? '<span class="tag">Draft</span>' : ""}</a>`,
        );
    }
    const total = [...groups.values()].flat().length;
    $("#total").textContent =
      total + (total === 1 ? " QUESTION" : " QUESTIONS");
    $("#groups").innerHTML =
      [...groups]
        .map(
          ([name, items], i) =>
            `<details ${query || i < 2 ? "open" : ""}><summary><span>${escape(name)}</span><small>${String(items.length).padStart(2, "0")}</small></summary>${items.join("")}</details>`,
        )
        .join("") || "<p>No matches. Try a different search.</p>";
  }
  $("#search").oninput = filter;
  filter();
}

function review() {
  document.title = "Your drafts · Fixture Lab";
  const items = all.filter((t) => drafts.has(t.id));
  $("#content").innerHTML =
    `<a class="aux" href="./">← All questions</a><h1>Your drafts</h1>
    ${
      items.length
        ? `<p>Choose which notes to send together. Sharing keeps your drafts here until you clear them.</p>
    ${items
      .map(
        (
          t,
        ) => `<section><label class="choice"><input type="checkbox" checked value="${t.id}">${escape(t.title)}</label>
    <p class="fact">${escape(drafts.get(t.id).text)}</p><div class="row"><a class="aux" href="${path(t)}">Edit draft</a>
    <small>${escape(drafts.get(t.id).name || "No name")}</small></div></section>`,
      )
      .join("")}
    ${controls()}<button class="secondary review" id="clear">Clear selected drafts</button>`
        : '<p>Write feedback on a question to see it here.</p><a class="primary-button review" href="./">Browse questions</a>'
    }`;
  if (!items.length) return;
  const selected = () =>
    items.filter((t) => $('input[value="' + t.id + '"]').checked);
  const update = wireControls(selected);
  $("#content").onchange = () => {
    update();
    $("#clear").disabled = !selected().length;
  };
  $("#clear").onclick = () => {
    if (
      !confirm(
        "Delete " + selected().length + " selected draft(s) from this browser?",
      )
    )
      return;
    try {
      for (const t of selected()) localStorage.removeItem(prefix + t.id);
      location.reload();
    } catch {
      notify("Couldn’t clear drafts. Check browser storage settings.");
    }
  };
}

function detail(t) {
  const next = all[all.indexOf(t) + 1];
  const entries = decisions(t);
  document.title = t.title + " · Fixture Lab";
  $("#content").innerHTML = `
    <div class="row"><a class="aux" href="./">← All questions</a><button id="link" class="secondary">Copy page link</button></div>
    <div class="question-layout"><div class="question"><div class="eyebrow"><span class="eyebrow-rule"></span>${escape(t.group)} / ${escape(t.title)}</div>
    <h1>${escape(t.question)}</h1><p class="fact">${escape(t.context)}</p>
    ${entries.length ? `<section class="decision"><h2>Decision history</h2>${entries.map((d) => `<small>${escape(d.date)} · ${escape(d.status)}</small><p>${escape(d.summary)}</p>`).join("")}</section>` : ""}
    </div><section class="reply"><h2>Your feedback</h2>
    <label for="body">${escape(t.prompt)}</label>
    <textarea id="body" placeholder="I think we should…" rows="4"></textarea>
    <label for="name">Name (optional)</label><input id="name" maxlength="60" placeholder="Your name">
    <p id="saved" class="meta" role="status"></p>${controls()}</section></div>
    <div class="row next"><a class="aux" href="./?drafts">Review drafts</a>
    ${next ? '<a class="aux" href="' + path(next) + '">Next · ' + escape(next.title) + " →</a>" : ""}</div>`;
  $("#link").onclick = () => deliver(url(t));
  const text = $("#body"),
    name = $("#name");
  text.value = drafts.get(t.id)?.text || "";
  name.value = drafts.get(t.id)?.name || "";
  const update = wireControls(() => (drafts.has(t.id) ? [t] : []));
  function hint() {
    $("#saved").textContent = !storageAvailable
      ? "Storage unavailable. Copy or share before leaving."
      : drafts.has(t.id)
        ? "Draft saved on this device. Share when ready."
        : "Drafts save here as you type.";
  }
  function save() {
    const draft = { text: text.value, name: name.value.trim() };
    if (draft.text.trim()) drafts.set(t.id, draft);
    else drafts.delete(t.id);
    try {
      if (drafts.has(t.id))
        localStorage.setItem(prefix + t.id, JSON.stringify(draft));
      else localStorage.removeItem(prefix + t.id);
    } catch {
      storageAvailable = false;
    }
    notify("");
    updateCount();
    update();
    hint();
  }
  text.oninput = name.oninput = save;
  hint();
  update();
}

async function read(path) {
  const response = await fetch(path);
  if (!response.ok) throw Error("Missing fixture data");
  return response.json();
}
try {
  all = topics(await read("../season.json"));
  log = await read("./history.json");
  loadDrafts();
  const topic = all.find((t) => t.id === params.get("topic"));
  if (topic) detail(topic);
  else if (params.has("drafts")) review();
  else {
    home();
    if (params.has("topic")) notify("Unknown question. Choose one below.");
  }
  window.addEventListener("pageshow", (e) => {
    if (e.persisted) location.reload();
  });
} catch {
  $("#content").textContent =
    "Couldn’t load the questions. Reload this page to try again.";
}
