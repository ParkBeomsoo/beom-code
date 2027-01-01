"use strict";
// Session state lives only in the active window. Never put draft content into preferences.
const sessionDrafts=new Map();
let sessionTicket=0;
function rememberDraft(){
  const input=$("#msg");
  if(!S.current || S.detail?.run.id!==S.current || !input) return;
  const feed=$("#feed");
  sessionDrafts.set(S.current,{message:input.value,atts:[...(S.msgAtts||[])],
    tab:S.tab,start:input.selectionStart,end:input.selectionEnd,
    top:feed && feed.scrollHeight-feed.scrollTop-feed.clientHeight>12?feed.scrollTop:null});
}
function restoreDraft(saved) {
  const input=$("#msg");
  if(!input)return;
  if(saved && !input.value) {
    S.msgAtts=saved.atts;
    input.value=saved.message;
    input.setSelectionRange(saved.start,saved.end);
    input.dispatchEvent(new Event("input",{bubbles:true}));
    if(saved.top!==null && $("#feed"))$("#feed").scrollTop=saved.top;
  }
  drawMsgAtts();updateSendMode();
}
const newGlyphs={
  dock:'<rect x="2.75" y="4" width="18.5" height="16" rx="3"/><path d="M9 4v16m7-11-3 3 3 3"/>',
  undock:'<rect x="2.75" y="4" width="18.5" height="16" rx="3"/><path d="M9 4v16m4-11 3 3-3 3"/>',
  compose:'<path d="M20 13v5q0 2-2 2H6q-2 0-2-2V6q0-2 2-2h5M9 15l.7-3.6 8-8a2.1 2.1 0 0 1 3 3l-8 8L9 15Zm7-10 3 3"/>',
  team:'<rect x="3" y="5" width="18" height="14" rx="4"/><path d="M8.5 10v4M15.5 10v4M6 2v3m12-3v3"/>',
  agent:'<rect x="3" y="5" width="18" height="14" rx="4"/><path d="M8.5 10v4M15.5 10v4M6 2v3m12-3v3"/>',
  folder:'<path d="M3 17.8V6.4A2.4 2.4 0 0 1 5.4 4H10l2.7 3h5.9A2.4 2.4 0 0 1 21 9.4v8.4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2ZM3 10h18"/>',
  panel:'<rect x="2.75" y="4" width="18.5" height="16" rx="3"/><path d="M15 4v16m-8-11 3 3-3 3"/>',
  ray:'<rect x="1" y="1" width="22" height="22" rx="6" stroke="none" fill="currentColor"/><path d="m6.7 8.3 3.6 3.6-3.6 3.6m6.2.1h4.6" stroke-width="1.9" stroke="var(--onmark)"/>',
  globe:'<rect x="2.5" y="4" width="19" height="16" rx="3"/><path d="M3 9h18m-14.5-2.5H7m3 0h.5"/>',
  shield:'<path d="M12 2.7 20 6v5.3c0 4.7-4.2 8.4-8 10-3.8-1.6-8-5.3-8-10V6l8-3.3Zm-3.5 9.1 2.4 2.4 4.8-5"/>',
  sliders:'<path d="M3 7h3m5 0h10M3 17h10m5 0h3"/><circle cx="8.5" cy="7" r="2.5"/><circle cx="15.5" cy="17" r="2.5"/>',
  clip:'<path d="m15.5 8-7 7a2 2 0 0 0 3 3l8.3-8.3a4 4 0 0 0-5.7-5.7L4.6 13.5a5.3 5.3 0 0 0 7.5 7.5L21 12"/>',
  play:'<path d="M6.5 5.8q0-2 1.9-1L19 11q1.7 1 0 2l-10.6 6.2q-1.9 1-1.9-1Z"/>',
  up:'<path d="M12 19.5v-15m-6.6 6.6L12 4.5l6.6 6.6" stroke-width="2.2"/>',
  dockchanges:'<path d="M13 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V10l-7-7v7h7M8 15h8m-4-4v8"/>',
  dockchecks:'<path d="m3 8 2.5 2.5L10 5m-7 11 2.5 2.5L10 13m3-5h8m-8 8h8"/>',
  tools:'<path d="m4 5 6.5 7L4 19m9-1h7"/>',
  turnRing:'<circle cx="12" cy="12" r="8.6"/><path d="M12 7.5v5l3.2 1.9"/>',
  doneRing:'<circle cx="12" cy="12" r="8.6"/><path d="m8 12 2.5 2.6L16 9"/>',
  busyRing:'<circle cx="12" cy="12" r="8.6" stroke-opacity=".28"/><path d="M12 3.4a8.6 8.6 0 0 1 8.6 8.6" stroke-width="2.3"/><circle cx="12" cy="12" r="3" fill="currentColor" stroke="none"/>',
  haltRing:'<circle cx="12" cy="12" r="8.6"/><path d="M10 9v6m4-6v6"/>',
  errorRing:'<circle cx="12" cy="12" r="8.6"/><path d="M12 8v5m0 3v.1"/>',
  codeMark:'<path fill="currentColor" stroke="none" fill-rule="evenodd" d="M5 2h10.5c6.1 0 8.2 6.1 3 9.5 5.2 2.6 3 10.5-4.5 10.5H1.3l2.9-9.1h5L8 17.6h5.7c3 0 3.6-4 .6-4H11l1.1-3.7h1.6c3.1 0 3.4-3.5.7-3.5H8.7l-1.3 4.3h-5Z"/>'
};
Object.assign(ICONS,newGlyphs);
$(".brand").prepend(ico("codeMark","studio-mark"));
$(".session-wordmark").prepend(ico("codeMark","studio-mark"));
$("#fold-session").append(ico("dock"));
$("#new-session").prepend(ico("compose"));
$(".session-search").prepend(ico("find"));
$("#switcher").prepend(ico("undock"));
$("#newbtn .plus").replaceWith(ico("compose"));
$("#connections").prepend(ico("team"));
$(".appearance-trigger .ico").replaceWith(ico("sliders"));
$("#switcher kbd").textContent=MOD+" B";
$("#new-session kbd").textContent=MOD+" N";
$(".session-search kbd").textContent=MOD+" K";
function sessionStats(count,waiting){
  $("#session-count").textContent=count;
  const me=$("#ready-sessions");
  me.hidden=!waiting&&!S.needsMe;
  me.setAttribute("aria-pressed",String(!!S.needsMe));
  me.title = t(S.needsMe ? "모든 세션 보기" : "답변이나 승인이 필요한 세션만 보기");
  me.replaceChildren(ico("turnRing"),(S.needsMe?t("전체 보기"):t("내 차례")+" "+waiting));
}
const sessionPath=s=>(s||"").replace(/[\\/]+$/,"").split(/[\\/]/).pop();
const folderState=new Set();
function sessionFolder(path,rows){
  const head=h("summary",{title:path},ico("chev"),ico("folder"),h("span",{},sessionPath(path)||path),h("span",{},String(rows.length)));
  const fold=h("details",{class:"session-group",open:!folderState.has(path)},head,...rows);
  fold.ontoggle=()=>{if(fold.isConnected)fold.open?folderState.delete(path):folderState.add(path)};
  return fold;
}
function decorateSession(el, r, more) {
  const state={turn:"turnRing",check:"turnRing",idle:"haltRing",fail:"errorRing",run:"busyRing",wait:"busyRing",ok:"doneRing"}[r.tone]||"haltRing";
  const status = r.status;
  const name = h("span", { class: "t", text: r.name || "프로젝트" });
  const folder=sessionPath(r.target_root);
  more.setAttribute("aria-label",name.textContent+" · "+t("이름 바꾸기 · 숨기기"));
  el.dataset.session=r.id;
  el.dataset.tone=r.tone;
  el.setAttribute("aria-current",String(S.current===r.id));
  const meta=h("div",{class:"session-meta"},h("span",{class:"status-text"},status),
      h("span",{class:"repository",title:r.target_root},S.byFolder?r.mode_text:(folder||r.mode_text)));
  el.replaceChildren(ico(state,"s-status"),name,meta,h("span",{class:"age"},I18N.lang==="ko"?ago(r.created_at).replace(" 전",""):t(ago(r.created_at))),more);
  el.title=[r.name,t(r.mode_text),t(r.status),r.target_root].filter(Boolean).join(" · ");
}
(function setupDividers() {
  const app=$("#app"),inspector=$("#right");
  const make=(side,label)=>{
    const elem=h("div",{class:"resizer "+side,tabindex:"0",role:"separator","aria-label":label+" 폭",
      "aria-controls":side==="l"?"history":"right","aria-orientation":"vertical",
      title:label+" 크기 조절 · 드래그 또는 방향키 · 두 번 클릭하면 기본 너비"});
    app.append(elem);return elem;
  };
  const left=make("l","세션 목록"),right=make("r","검토 패널");
  // Read legacy widths once. Do not overwrite them on smaller screens.
  if (!stash.migrated) {
    try {
      const oldSide = Number(localStorage.getItem("wb.w.side"));
      const oldRight = Number(localStorage.getItem("wb.w.right"));
      if (oldSide > 0) stash.dock = oldSide;
      if (oldRight > 0) stash["rail-focus"] = oldRight;
      stash.migrated = true;
      persist();
    } catch { /* No persistent storage. */ }
  }
  const key=()=>app.classList.contains("sessions-on")?"dock":"drawer";
  const current=()=>pageRoot.dataset.presentation;
  const clamp=(n,min,max)=>Math.max(min,Math.min(max,Math.round(n)));
  const set=(elem,k,v)=>{if(elem.getAttribute(k)!==String(v))elem.setAttribute(k,v);};
  const px=(v)=>Math.round(v)+"px";
  function apply(){
    const width=innerWidth;
    const pinned=app.classList.contains("sessions-on");
    const mode=current(), split=mode==="glass";
    const hasRight=!app.matches(".home,.rclosed,.browsing") && width>760;
    const padding=split?46:0;
    const minChat=width>=1270?534:464;
    const low=230,railMin=298;
    const maxSide=pinned?Math.min(510,width-padding-minChat-(hasRight?railMin:0)):Math.min(520,width-24);
    const side=clamp(stash[key()]||(pinned?282:326),Math.min(low,maxSide),maxSide);
    const avail=width-(pinned?side:0)-padding;
    const maxRail=Math.max(railMin,Math.min(avail-minChat,width*(isReverse() ? .42 : .4),760));
    const initial=clamp(avail*(isReverse() ? .372 : .344),350,510);
    const rail=clamp(stash["rail-"+mode]||initial,railMin,maxRail);
    app.style.setProperty("--dock",px(side));
    app.style.setProperty("--right-w",px(rail));
    app.classList.toggle("snug",avail-(hasRight?rail:0)<630);
    app.classList.toggle("compact-rail",rail<353);
    const bounds=inspector.getBoundingClientRect();
    for(const [el,x,w,lo,hi] of [[left,side,side,Math.min(low,maxSide),maxSide],[right,bounds[isReverse()?"right":"left"],rail,railMin,maxRail]]){
      el.style.left=px(x);
      set(el,"aria-valuenow",w);set(el,"aria-valuemin",lo);set(el,"aria-valuemax",Math.floor(hi));
      set(el,"aria-valuetext",w+"px");
    }
  }
  for (const el of [left,right]){
    let drag=null;
    const dir=()=>el===left||isReverse()?1:-1;
    const pref=()=>el===left?key():"rail-"+current();
    const size=()=>Number(el.getAttribute("aria-valuenow"));
    const reset=()=>{delete stash[pref()];apply();persist();};
    const change=(width)=>{
      stash[pref()]=clamp(width,Number(el.getAttribute("aria-valuemin")),Number(el.getAttribute("aria-valuemax")));apply();
    };
    el.addEventListener("pointerdown",e=>{
      if(e.button!==0||!e.isPrimary)return;
      e.preventDefault();drag={x:e.clientX,initial:size()};el.setPointerCapture(e.pointerId);
      document.body.classList.add("resizing");el.classList.add("drag");
    });
    el.addEventListener("pointermove",e=>{if(drag && el.hasPointerCapture(e.pointerId))change(drag.initial+dir()*(e.clientX-drag.x));});
    el.addEventListener("lostpointercapture",()=>{
      drag=null;el.classList.remove("drag");document.body.classList.remove("resizing");persist();
    });
    el.addEventListener("dblclick",reset);
    el.addEventListener("keydown",e=>{
      if(e.key==="Enter"||e.key==="Home"){e.preventDefault();reset();return;}
      if(!["ArrowLeft","ArrowRight"].includes(e.key))return;
      e.preventDefault();change(size()+dir()*(e.key==="ArrowLeft"?-1:1)*(e.shiftKey?36:12));persist();
    });
  }
  const observer=new ResizeObserver(apply);
  observer.observe(app);observer.observe(inspector);
  new MutationObserver(apply).observe(app,{attributes:true,attributeFilter:["class"]});
  window.addEventListener("resize",apply);apply();
})();
$("#start-search").prepend(ico("find"));
$("#start-search kbd").textContent=MOD+" K";
localizeWorkspace();
connectWorkspace();
