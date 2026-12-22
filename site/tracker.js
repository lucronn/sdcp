"use strict";

async function startTracker() {
  const embedded = document.getElementById("progress-catalog");
  let catalog;
  if (embedded) {
    catalog = JSON.parse(embedded.textContent);
  } else {
    // An older cached page still uses the standalone file.
    const response = await fetch("catalog.json");
    if (!response.ok) throw new Error("Catalog unavailable");
    catalog = await response.json();
  }
  const media = new Map(catalog.recordings.map((m) => [m.id, m]));
  for (const item of catalog.recordings) {
    for (const alias of item.aliases ?? []) media.set(alias, item);
  }
  const entries = new Map(catalog.milestones.map((m) => [m.id, m]));
  const tabs = [...document.querySelectorAll("[data-section]")];
  const panels = [...document.querySelectorAll(".panel")];
  const search = document.getElementById("search");
  const more = document.getElementById("more");
  const empty = document.getElementById("empty");
  const status = document.getElementById("status");
  const dialog = document.getElementById("player");
  const screen = document.getElementById("screen");
  const links = document.getElementById("player-links");
  const scope = document.getElementById("recording-scope");
  const bookmarks = new Map([
    ["latest", catalog.milestones[0]?.id ?? "milestones"],
    ["latest-replay", document.querySelector(".featured")?.dataset.play ?? "replays"],
  ]);
  const pageSize = 12;
  const labels = {
    milestones: "milestones",
    replays: "replays",
    "open-work": "work items",
  };
  let section = "milestones";
  let limit = pageSize;
  let openedByClick = false;

  function filter() {
    const terms = search.value
      .toLocaleLowerCase()
      .trim()
      .split(/\s+/)
      .filter(Boolean);
    const items = [
      ...document.getElementById(section).querySelectorAll("[data-item]"),
    ];
    let matched = 0;
    for (const item of items) {
      const content = (
        item.textContent +
        " " +
        (media.get(item.id)?.key || "")
      ).toLocaleLowerCase();
      const isWorking = Boolean(media.get(item.id)?.working);
      const inScope = section !== "replays" || !scope || scope.value === "all" ||
        (scope.value === "working" ? isWorking : Boolean(media.get(item.id)?.entries.length));
      const matches = inScope && terms.every((term) => content.includes(term));
      if (matches) matched++;
      item.hidden = !matches || matched > limit;
    }
    more.hidden = matched <= limit;
    more.textContent =
      "Show " + Math.min(pageSize, Math.max(0, matched - limit)) + " more";
    empty.hidden = matched !== 0;
    status.textContent =
      "Showing " +
      Math.min(limit, matched) +
      " of " +
      matched +
      " " +
      labels[section];
  }

  function select(next) {
    if (section !== next) {
      search.value = "";
      limit = pageSize;
    }
    section = next;
    for (const panel of panels) panel.hidden = panel.id !== section;
    for (const tab of tabs) {
      if (tab.dataset.section === section)
        tab.setAttribute("aria-current", "page");
      else tab.removeAttribute("aria-current");
    }
    search.placeholder = "Search " + labels[section];
    filter();
  }

  function stopPlayback() {
    const video = screen.querySelector("video");
    if (video) video.pause();
    if (dialog.open) dialog.close();
    screen.replaceChildren();
    links.replaceChildren();
  }

  function showPlayer(item, cue) {
    stopPlayback();
    document.getElementById("player-title").textContent = item.title;
    const view = document.createElement(item.kind === "GIF" ? "img" : "video");
    if (view instanceof HTMLVideoElement) {
      view.controls = true;
      view.playsInline = true;
      view.poster = item.poster;
      view.preload = "metadata";
    } else view.alt = item.title;
    const start = view instanceof HTMLVideoElement && /^t=[0-9]+(?:\.[0-9]+)?$/.test(cue);
    view.src = start ? item.url + "#" + cue : item.url;
    screen.append(view);
    const source = document.createElement("a");
    source.href = item.original;
    source.textContent = "Original recording";
    links.append(source);
    for (const id of item.entries) {
      const entry = entries.get(id);
      if (!entry) continue;
      const a = document.createElement("a");
      a.href = "#" + entry.id;
      a.textContent = entry.title;
      links.append(a);
    }
    dialog.showModal();
    if (openedByClick && view instanceof HTMLVideoElement)
      view.play().catch(() => {});
  }

  function route(scroll) {
    const [fragment, cue] = location.hash.slice(1).split("?");
    const id = bookmarks.get(fragment) ?? fragment;
    if (media.has(id)) {
      if (!tabs.some((tab) => tab.hasAttribute("aria-current")))
        select("replays");
      showPlayer(media.get(id), cue);
      return;
    }
    stopPlayback();
    openedByClick = false;
    if (entries.has(id)) {
      select("milestones");
      const list = [...document.querySelectorAll("#milestones [data-item]")];
      const target = document.getElementById(id);
      search.value = "";
      limit = Math.max(
        pageSize,
        Math.ceil((list.indexOf(target) + 1) / pageSize) * pageSize,
      );
      filter();
      target.open = true;
      if (scroll) target.scrollIntoView({ block: "start" });
      return;
    }
    if (scope && (id === "replays" || id === "working-footage" || id === "milestone-recordings")) {
      scope.value = { "working-footage": "working", "milestone-recordings": "milestones" }[id] || "all";
      limit = pageSize;
      select("replays");
      if (scroll) document.getElementById("archive").scrollIntoView();
      return;
    }
    select(Object.hasOwn(labels, id) ? id : "milestones");
    if (scroll && Object.hasOwn(labels, id))
      document.getElementById("archive").scrollIntoView();
  }

  document.addEventListener("click", (event) => {
    const link = event.target.closest("a[data-play]");
    if (
      !link ||
      event.ctrlKey ||
      event.metaKey ||
      event.shiftKey ||
      event.altKey
    )
      return;
    const item = media.get(link.dataset.play);
    if (!item || typeof dialog.showModal !== "function") return;
    event.preventDefault();
    openedByClick = true;
    const target = link.hash.startsWith("#replay-") ? link.hash : "#" + item.id;
    history.pushState({ trackerPlayer: true }, "", target);
    route(false);
  });
  function closePlayer() {
    if (history.state?.trackerPlayer) history.back();
    else {
      history.replaceState(null, "", "#replays");
      route(true);
    }
  }
  document.getElementById("close").addEventListener("click", closePlayer);
  dialog.addEventListener("cancel", (event) => {
    event.preventDefault();
    closePlayer();
  });
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) closePlayer();
  });
  scope?.addEventListener("change", () => {
    const target = { working: "working-footage", milestones: "milestone-recordings", all: "replays" }[scope.value];
    location.hash = target;
  });
  search.addEventListener("input", () => {
    limit = pageSize;
    filter();
  });
  document.getElementById("reset").addEventListener("click", () => {
    search.value = "";
    limit = pageSize;
    filter();
    search.focus();
  });
  more.addEventListener("click", () => {
    limit += pageSize;
    filter();
  });
  window.addEventListener("hashchange", () => route(true));
  route(Boolean(location.hash));
}

startTracker().catch(() => {
  document.querySelector(".search-wrap").hidden = true;
  document.querySelectorAll(".panel, [data-item]").forEach((item) => {
    item.hidden = false;
  });
});
