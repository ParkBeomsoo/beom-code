// Studio chrome stays mounted while the native bridge refreshes the workspace.
(() => {
  "use strict";
  const root = document.documentElement;
  const app = $("#app");
  const history = $("#history");
  const agents = $("#agents");
  const switcher = $("#switcher");
  const connections = $("#connections");
  const search = $("#runq");
  const theme = $(".appearance-trigger");
  const curtain = $(".curtain");

  // Small, round-ended glyphs for the toolbar, composer and launch modes.
  const paths = {
    spark: "m5 19 9.8-9.8 2 2L7 21H5v-2Zm9.8-9.8 2-2 2 2-2 2M8 3v6M5 6h6m8 9v5m-2.5-2.5h5M15 3h.1",
    branch: "M6 9v6m0-1c1-3 11 .5 11-5M3 6a3 3 0 1 0 6 0 3 3 0 1 0-6 0Zm11 0a3 3 0 1 0 6 0 3 3 0 1 0-6 0ZM3 18a3 3 0 1 0 6 0 3 3 0 1 0-6 0Z",
    doc: "M12 4H6a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-7M8 16l1-4L18 3a2 2 0 0 1 3 3l-9 9Z",
    chat: "M9 18H6l-3 3V8a4 4 0 0 1 4-4h10a4 4 0 0 1 4 4v6a4 4 0 0 1-4 4h-4M8 11h.2m3.7 0h.2m3.7 0h.2",
    list: "M10 6h10M10 12h10M10 18h10M3 6l1.2 1.2L7 4.4M3 12l1.2 1.2L7 10.4M3 18l1.2 1.2L7 16.4",
    light: "M7 12a5 5 0 1 0 10 0 5 5 0 1 0-10 0ZM12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1",
    dark: "M11 3a9 9 0 1 0 10 10 8 8 0 0 1-10-10Z",
    system: "M4 4h16q2 0 2 2v9q0 2-2 2H4q-2 0-2-2V6q0-2 2-2Zm8 13v4m-4 0h8"
  };
  for (const [key, d] of Object.entries(paths)) ICONS[key] = `<path d="${d}"/>`;
  // The popup owns focus only when space is too limited for a pinned list.
  const wide = () => innerWidth >= 1020;
  let pinned=true;
  try { pinned=localStorage.getItem("beom.sessions.open")!=="0"; } catch {}
  function stashSession(value) {
    pinned=value;
    try{localStorage.setItem("beom.sessions.open",value?"1":"0");}catch{}
  }
  function syncDock() {
    const fixed=wide() && pinned;
    const visible=fixed||panel===history;
    history.hidden=!visible;
    app.classList.toggle("sessions-on",fixed);
    app.classList.toggle("history-open",visible);
    switcher.setAttribute("aria-expanded",String(visible));
    $("#fold-session").title = t("세션 닫기") + " (" + MOD + "+B)";
  }
  function changeDock() {
    closePop();
    if(!wide())return toggle(history);
    dismiss(false);
    stashSession(!pinned);
    syncDock();
    if(!pinned)switcher.focus({preventScroll:true});
    else history.querySelector(".run.on")?.scrollIntoView({block:"nearest"});
  }
  function focusSessionSearch() {
    closePop();
    if(wide()){
      dismiss(false);stashSession(true);syncDock();
    } else if(panel!==history)toggle(history);
    showSearch();
  }
  function showSearch(){
    $("#start-search").hidden=true;
    $(".session-search").hidden=false;
    search.focus();
    search.select();
  }
  function hideSearch(){
    if(search.value)return;
    $(".session-search").hidden=true;
    $("#start-search").hidden=false;
  }
  $("#start-search").onclick=showSearch;
  search.addEventListener("blur",hideSearch);
  let panel = null;
  let restore = null;
  const control = el => el === history ? switcher : connections;
  function dismiss(returnFocus = true) {
    if (!panel) return;
    control(panel).setAttribute("aria-expanded", "false");
    curtain.hidden = panel.hidden = true;
    if (panel === history && search.value) {
      search.value = "";
      search.dispatchEvent(new Event("input"));
    }
    if(panel===history)hideSearch();
    panel = null;
    syncDock();
    if (returnFocus && restore?.isConnected) restore.focus({ preventScroll: true });
    restore = null;
  }
  function toggle(el) {
    closePop();
    if (panel === el) return dismiss();
    const previous = restore || document.activeElement;
    dismiss(false);
    restore = previous;
    panel = el;
    curtain.hidden = el.hidden = false;
    control(el).setAttribute("aria-expanded", "true");
    syncDock();
    if (el === history) {
      showSearch();
      history.querySelector(".run.on")?.scrollIntoView({ block: "nearest" });
    } else {
      const rect = connections.getBoundingClientRect();
      agents.style.left = Math.max(10, Math.min(innerWidth - agents.offsetWidth-10, rect.left))+"px";
      agents.style.top = Math.min(rect.bottom + 10, innerHeight - agents.offsetHeight - 12)+"px";
      agents.focus({ preventScroll: true });
    }
  }
  for (const [index, button] of [...history.querySelectorAll(".run-order button")].entries()) {
    button.onclick = () => {
      S.byFolder = index === 2;
      S.groupRuns = index === 1;
      for (const b of button.parentElement.children) b.setAttribute("aria-pressed", String(b === button));
      renderSide();
      $("#runs").scrollTop = 0;
    };
  }
  switcher.onclick = () => changeDock();
  $("#fold-session").onclick=()=>changeDock();
  $("#new-session").onclick=()=>{dismiss(false);$("#newbtn").click();};
  $("#ready-sessions").onclick=()=>{S.needsMe=!S.needsMe;renderSide();$("#runs").scrollTop=0;};
  syncDock();
  window.addEventListener("resize",()=>{
    if (panel === history && wide()) {stashSession(true);dismiss(false);}
    syncDock();
  });
  connections.onclick = () => toggle(agents);
  curtain.onclick = () => dismiss();
  $(".studio-bar").addEventListener("click", e => {
    if (!e.target.closest(".switcher,.connections")) dismiss(false);
  }, true);
  $("#runs").addEventListener("click", e => {
    if (e.target.closest(".run.on") && !e.target.closest(".more")) {
      e.stopPropagation();
      dismiss();
    }
  }, true);
  $("#runs").addEventListener("click", e => {
    if (e.target.closest(".run") && !e.target.closest(".more")) dismiss(false);
  });
  window.addEventListener("resize", () => { if (panel === agents) dismiss(); });

  // Let the original menus own their events. Never let keys typed in a
  // launcher approve a change or answer a permission prompt behind it.
  document.addEventListener("keydown", e => {
    if (e.isComposing || document.querySelector(".dialog-scrim,.reader,.lightbox")) return;
    if (openPop &&
        ((modKey(e) && e.key === "Enter") || /^[yn]$/i.test(e.key))) {
      e.stopImmediatePropagation();
      return;
    }
    if (modKey(e) && !e.altKey && !e.shiftKey && e.code === "KeyK") {
      e.preventDefault();
      e.stopImmediatePropagation();
      focusSessionSearch();
      return;
    }
    if (modKey(e) && !e.altKey && !e.shiftKey && e.code==="KeyB") {
      e.preventDefault();e.stopImmediatePropagation();changeDock();return;
    }
    if(!panel && wide() && history.contains(e.target) && !openPop){
      if(e.key==="Escape"){
        e.preventDefault();e.stopImmediatePropagation();
        if(search.value){search.value="";search.dispatchEvent(new Event("input"));search.focus();}
        else ($("#msg")||$("#new-session")).focus();
        return;
      }
      if(!modKey(e) && e.key==="Enter" && e.target===search){e.preventDefault();e.stopImmediatePropagation();const row=history.querySelector(".run");if(row){row.click();search.value="";search.dispatchEvent(new Event("input"));hideSearch();$("#msg")?.focus();}return;}
      if((modKey(e)&&e.key==="Enter")||/^[yn]$/i.test(e.key)) {e.stopImmediatePropagation();return;}
    }
    if (!panel && !history.contains(e.target)) return;
    if (panel && modKey(e) && e.code === "Backslash") { e.preventDefault(); e.stopImmediatePropagation(); return; }
    if (modKey(e) && e.code === "KeyN") { dismiss(false); return; }
    if (e.key === "Escape") {
      e.preventDefault();
      e.stopImmediatePropagation();
      if (openPop) closePop();
      else dismiss();
      return;
    }
    if (panel && e.key === "Tab") {
      const scope = openPop || panel;
      const targets = [...scope.querySelectorAll("input, button:not(:disabled), [tabindex='0']")]
        .filter(n => n.getClientRects().length && getComputedStyle(n).visibility !== "hidden");
      const index = targets.indexOf(document.activeElement);
      if (targets.length && (index < 0 || (e.shiftKey ? index === 0 : index === targets.length - 1))) {
        e.preventDefault();
        targets[e.shiftKey ? targets.length - 1 : 0].focus();
      }
    }
    if ((modKey(e) && e.key === "Enter") || /^[yn]$/i.test(e.key)) e.stopImmediatePropagation();
    if (openPop) return;
    if (e.key === "Enter" && !modKey(e) && (e.target === search || e.target.matches(".run,.toggle,.toolsrow"))) {
      e.preventDefault();
      (e.target === search ? history.querySelector(".run") : e.target)?.click();
    }
    if ((panel !== history && !history.contains(e.target)) || !["ArrowDown", "ArrowUp"].includes(e.key)) return;
    const rows = [search, ...history.querySelectorAll(".run,.toggle,summary")].filter(el=>el.getClientRects().length);
    const dir = e.key === "ArrowDown" ? 1 : -1;
    e.preventDefault();
    rows[(rows.indexOf(e.target) + dir + rows.length) % rows.length].focus();
  }, true);

  function updateNavigation() {
    const count = S.runs.filter(r => !r.archived && ["turn", "check"].includes(r.tone)).length;
    const badge = $("#pending");
    badge.querySelector("b").textContent = String(count);
    badge.hidden = !count;
    badge.title = badge.querySelector("[data-t]").textContent;


    const label = switcher.querySelector("[data-t]").textContent;
    switcher.title = label + " (" + MOD + "+B)" + (count && badge.title ? " · " + badge.title + " " + count : "");
    const ready = S.agents.filter(a => a.ready).length;
    $("#connected").textContent = ready + "/" + S.agents.length;
    $("#switcher").setAttribute("aria-label", switcher.title);
    connections.classList.toggle("ready", !!ready);
    for (const el of document.querySelectorAll(".run,.group.toggle,.agent.toolsrow")) {
      el.tabIndex = 0;
      el.setAttribute("role", "button");
    }
    for (const b of document.querySelectorAll("#usagebtn,#databtn,#newbtn,#connections")) {
      const name = b.querySelector("[data-t]")?.textContent || b.title;
      b.title = name;
      if (b.matches(".databtn,#newbtn")) b.setAttribute("aria-label", name);
    }
  }
  new MutationObserver(updateNavigation).observe(agents, { childList: true });
  updateNavigation();

  theme.addEventListener("mousedown", event => event.stopPropagation());
  theme.onclick = () => choosePresentation(theme);
})();
