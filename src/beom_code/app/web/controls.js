// Workspace navigation, review summaries and appearance preferences.
const studioPaths = {
  chev: "m9 5 7 7-7 7",
  dockprogress: "M3 12h4l3-8 4 16 3-8h4",
  dockspec: "M9 5H6a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-3M9 3h6v4H9Zm0 11 2 2 4-5",
  dockchecks: "M8 3h8M10 3v7l-6 9q-.7 2 2 2h12q2.7 0 2-2l-6-9V3M8 14h8",
  dockchanges: "M6 5h15M6 12h15M6 19h15M1.5 5H2m-.5 7H2m-.5 7H2",
  dockbrief: "M6 3h8l4 5v13H6zM14 3v5h4m-9 5h6m-6 4h6",
  steps: "M5 5v8q0 5 5 5h9m-4-4 4 4-4 4",
  tools: "m4 6 6 6-6 6m8 0h8",
  write: "M16 5 19 8M5 15 17 3a2 2 0 0 1 3 3L8 18l-5 1.5ZM13 20h8",
  approve: "M4 12l5 5L20 6",
  corner: "M20 5v7q0 3-3 3H5m4-4-4 4 4 4",
  next: "M4 12h16m-6-6 6 6-6 6",
  save: "M5 5q0-2 2-2h10q2 0 2 2v16l-7-5-7 5Z",
  link: "M9.5 14.5 14.5 9.5M10 7l2-2a5 5 0 0 1 7 7l-2 2M14 17l-2 2a5 5 0 0 1-7-7l2-2"
};
for (const [n,d] of Object.entries(studioPaths)) ICONS[n] = '<path d="'+d+'"/>';
ICONS.signal = '<path d="M2 13h3l3-8 3 14 3-9 2 5 2-3h4"/>';
const liveMark=$("#connected");
const updateLabel=()=>{
  const value=liveMark.textContent;
  const status=$("#connections [data-t]").textContent+" "+value;
  $("#connections").title=status;
  $("#connections").setAttribute("aria-label",status);
  $("#switcher").setAttribute("aria-label", $("#switcher").title);
};
new MutationObserver(updateLabel).observe(liveMark,{childList:true});
updateLabel();
function responder(it) {
  return h("div", { class:"byline" },ico("ray"), h("b",{},agentName(S.detail.run.agent)),h("span",{text:hhmm(it.at)}));
}
function canPair(D) {
  const R=D.reviews;
  if(!D.spec?.cases || !R?.expectations || !R?.count || !R.requirements?.length || !gateOpen() || bothPending() || S.edit || D.asks?.length || D.plan?.steps?.length || !$("#feed .review-source.decide")) return false;
  if(["divergences","omitted","checks","tests_changed","case_changes"].some(k=>R[k]?.length)) return false;
  if (D.plan?.decisions?.length) return false;
  return R.expectations.every(e=>e.reqs?.length && e.reqs.every(id=>R.requirements.some(r=>r.id===id)));
}
function pairedSpec(p,D) {
  const R=D.reviews;
  p.classList.add("review-page");
  const title=h("div",{class:"review-title"},h("h2",{},"요구사항 검토"),h("span",{class:"await"},ico("clock"),"승인 대기"));
  const lead=h("p",{class:"lead"},"승인하면 아래 기준에 맞춰 구현하고 검증합니다. 기준이 바뀌면 다시 확인을 요청합니다.");
  const list=h("ol",{class:"requirements"});
  R.requirements.forEach(r=>{
    const linked=R.expectations.filter(e=>e.reqs.includes(r.id));
    const line=h("li",{},h("div",{class:"r-line"},h("span",{text:r.id}),h("strong",{text:r.text})));
    for(const e of linked) {
      const source=D.spec.cases.find(c=>c.reqs?.includes(r.id) && c.description === e.description);
      const name=e.case || source?.name;
      line.append(h("button",{class:"linked",title:"검증 탭 열기", onclick:()=>{S.tab="checks";renderRight();}},ico("steps"),ico("dockchecks"),h("span",{},"검증 항목"),
        h("code",{text:name || e.description}),ico("chev")));
      if(e.description && e.description!==r.text && e.description!==name) line.append(h("p",{class:"condition",text:e.description}));
    }
    list.append(line);
  });
  const cap=h("div",{class:"cap"},ico("signal"),h("span",{}, t("요구사항 {0}개").replace("{0}",R.requirements.length)),h("i"),t("검증 항목 {0}개").replace("{0}",R.expectations.length));
  const f=h("div",{class:"review-actions"});
  // Reuse the same callbacks and the same set of available actions as the review card.
  const controls=reviewCard(R,false).querySelector(".cf");
  for(const action of controls.querySelectorAll("button")){
    if(action.classList.contains("primary")) {
      action.replaceChildren(ico("approve"), t("기준 승인"), h("kbd",{},MOD+" Enter"));
    } else { action.replaceChildren(ico("write"), t("수정")); }
    f.append(action);
  }
  p.append(title,lead,cap,list);
  p.after(f);

}
function tagFeed() {
  for (const input of document.querySelectorAll("#feed .ef:not([aria-label])")) {
    input.setAttribute("aria-label",input.placeholder || input.title || t("편집"));
  }
  for (const el of document.querySelectorAll("#feed .lesson-act button:not(.bookmark)")) {
    el.classList.add("bookmark");el.setAttribute("aria-label",el.innerText);
    el.title=el.innerText+" · "+el.title;
    el.replaceChildren(ico("save"));
  }
  for(const el of document.querySelectorAll("#feed .work>summary:not(.new-work)")){
    el.classList.add("new-work");
    el.prepend(ico("tools"));
  }
}
const mounting = new MutationObserver(records => {
  if (records.some(({target}) => target.id === "main" || target.closest("#feed"))) tagFeed();
});
mounting.observe($("#main"),{childList:true,subtree:true});
const pageRoot = document.documentElement;
const designs={
  focus:{name:"집중",icon:"focusWindow",light:"#25262a",dark:"#f1f1f1",mode:"light"},
  review:{name:"검토",icon:"leftWindow",light:"#684d35",dark:"#e3c196",mode:"dark"},
  glass:{name:"분할",icon:"twinWindow",light:"#3e557a",dark:"#adc4f3",mode:"light"}
};
Object.assign(ICONS,{
 focusWindow:'<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M8 10h8m-8 4h6"/>',
 leftWindow:'<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M10 4v16M6 8h1m-1 4h1"/>',
 twinWindow:'<rect x="2.5" y="4" width="11" height="16" rx="2"/><rect x="16.5" y="4" width="5" height="16" rx="2"/>',
 prefs:'<path d="M4 7h8m4 0h4M4 17h3m4 0h9"/><circle cx="14" cy="7" r="2.5"/><circle cx="9" cy="17" r="2.5"/>',
 find:'<circle cx="10.5" cy="10.5" r="6.8"/><path d="m16 16 5 5"/>',
 moreDots:'<circle cx="5" cy="12" r="1" fill="currentColor"/><circle cx="12" cy="12" r="1" fill="currentColor"/><circle cx="19" cy="12" r="1" fill="currentColor"/>',
 round:'<circle cx="12" cy="12" r="9" stroke-opacity=".2"/><path d="M12 3a9 9 0 0 1 8.56 6.22" stroke-width="3"/>',
 trend:'<path d="M6 19v-6m6 6V6m6 13V9" stroke-width="2"/>',
 widen:'<path d="M9 3H4q-1 0-1 1v5m12-6h5q1 0 1 1v5m0 6v5q0 1-1 1h-5m-6 0H4q-1 0-1-1v-5"/>',
 drop:'<path d="m7 10 5 5 5-5"/>'
});
const art=$(".appearance-trigger");
const extras=$(".sidefoot");
const other=h("button",{class:"other",type:"button",title:"저장 공간 · 사용량 · 화면 언어","aria-expanded":"false"},ico("moreDots"));
art.replaceChildren(ico("prefs"),h("span",{},"디자인"));
extras.before(other);
extras.hidden=true;

$("#usagebtn svg").replaceWith(ico("trend"));
const setUtility = show => {
  extras.hidden=!show;other.setAttribute("aria-expanded",String(show));
  if(show) {
    const rect=other.getBoundingClientRect();
    extras.style.left=Math.max(10,Math.min(innerWidth-196,rect.right-184))+"px";
    extras.style.top=(rect.bottom+6)+"px";
    extras.querySelector("button").focus();
  }
};
other.onclick=()=>{ closePop();setUtility(extras.hidden); };
document.addEventListener("mousedown",e=>{ if(!extras.hidden&&!e.target.closest(".other,.sidefoot")) setUtility(false); },true);
document.addEventListener("keydown",e=>{
  if(!extras.hidden && e.key==="Escape"){ e.stopImmediatePropagation(); setUtility(false); other.focus(); }
},true);
window.addEventListener("resize", () => { if (!extras.hidden) setUtility(false); });
function openInspection(){
  if(rightClosed()) toggleRight();
  S.tab="spec";S.sig.right="";renderRight();decorateWorkspace();
  $("#right .seg2 .on")?.focus({preventScroll:true});
}
function decorateWorkspace(){
  if(!S.detail || !$("#feed"))return;
  const main=$("#app"),D=S.detail;
  const right=$("#right");
  const can=!!canPair(D);
  main.classList.toggle("pairable",can);
  let note=$(".review-invite");
  if(!note){
    note=h("button",{class:"review-invite",type:"button",onclick:openInspection,title:"요구사항과 검증 항목 열기"});
    $(".composer").prepend(note);
  }
  if(can) {
    note.replaceChildren(ico("dockspec"),h("strong",{},t("요구사항 {0}개").replace("{0}",D.reviews.requirements.length)),h("span",{},"승인 대기"),h("b",{},"검토하기"),ico("next"));
  }
  const meter=$("#meter");
  const head=$("#head");
  let step=head.querySelector(".phase");
  if(meter && !meter.hidden && !step){
    const current=meter.querySelector(".st.now span")?.textContent;
    const stages=[...meter.querySelectorAll(".st")];
    step=h("button",{class:"phase",type:"button", title:"진행 단계",onclick:e=>{
      const body=h("div",{class:"pathway"},...stages.map((item,j)=>h("div",{class:item.className},item.classList.contains("done")?ico("approve"):String(j+1),h("span",{},item.querySelector("span").textContent))));
      popover(e.currentTarget,{content:body,width:225});
    }},ico("round"),current || D.mode_text,ico("drop"));
    head.querySelector(".sp").after(step);
  }
  if (right) right.dataset.tab=S.tab;
}
const looks="wb.workspace.v1";
let stash={};
try{stash=JSON.parse(localStorage.getItem(looks)||"{}")||{}}catch{}
function persist(){try{localStorage.setItem(looks,JSON.stringify(stash))}catch{}}
function inkFor(hex){
  const c=[1,3,5].map(i=>parseInt(hex.slice(i,i+2),16)/255).map(n=>n<=0.04045?n/12.92:Math.pow((n+.055)/1.055,2.4));
  return .2126*c[0]+.7152*c[1]+.0722*c[2]>.19?"#111214":"#ffffff";
}
function chooseInk(){
  const id=pageRoot.dataset.presentation;
  const mode=stash[id]?.mode||designs[id].mode;
  const bright=mode==="system"?(matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light"):mode;
  const hex=stash[id]?.[bright]||designs[id][bright];
  pageRoot.dataset.theme=bright;
  pageRoot.dataset.appearance="workspace";
  pageRoot.style.setProperty("--action",hex);
  pageRoot.style.setProperty("--onmark",inkFor(hex));
  art.title=t(designs[id].name)+" · "+t("레이아웃과 색상");
  art.setAttribute("aria-label",t("디자인")+" · "+art.title);
  return {hex,bright,mode};
}
function setDesign(id){
  const end=$("#feed");
  const pinned=end&&end.scrollHeight-end.clientHeight-end.scrollTop<10;
  if(!Object.hasOwn(designs,id))id="focus";
  pageRoot.dataset.presentation=id;
  stash.current=id;
  chooseInk(); persist(); applyRight();
  if(S.current&&S.detail){
    if(!S.edit&&canPair(S.detail)&&!rightClosed())S.tab="spec";
    S.sig.right="";renderRun();
    if(pinned)end.scrollTop=end.scrollHeight;
  }
  window.dispatchEvent(new Event("resize"));
}
function choosePresentation(anchor){
  if(openPop?.classList.contains("appearance-menu")){closePop();return}
  const content=h("div",{class:"design-picker"});
  function refreshPanel(){
    const id=pageRoot.dataset.presentation;
    const {hex,bright,mode}=chooseInk();
    const choice=(items,selected,run)=>h("div",{class:"chooser"},...items.map(([value,label,glyph])=>h("button",{"aria-pressed":String(value===selected),"data-mode":value,onclick:()=>{run(value);persist();refreshPanel();}},ico(glyph),label)));
    const input=h("input",{type:"color",value:hex,"aria-label":"강조색",oninput:e=>{
      (stash[id]??={})[bright]=e.target.value;chooseInk();persist();content.querySelector("output").textContent=e.target.value.toUpperCase();
    }});
    content.replaceChildren(
      h("h3",{},"화면 구성"),
      choice(Object.entries(designs).map(([k,v])=>[k,v.name,v.icon]),id,setDesign),
      h("h3",{},"밝기"),
      choice([["light","밝게","light"],["dark","어둡게","dark"],["system","시스템","system"]],mode,v=>{(stash[id]??={}).mode=v;chooseInk();}),
      h("h3",{},"강조색"),h("div",{class:"tint-row"},input,h("output",{},hex.toUpperCase()),h("button",{onclick:()=>{delete (stash[id]??={})[bright];chooseInk();persist();refreshPanel();}},"기본색")),
      h("p",{},"색상과 밝기는 화면 구성별로 저장됩니다."));
  }
  refreshPanel();
  const menu=popover(anchor,{content,width:Math.min(338,innerWidth-16)});
  menu.classList.add("appearance-menu");
  menu.addEventListener("keydown",e=>{if(e.key==="Escape")anchor.focus()});
}
function localizeWorkspace() {
  art.querySelector("span:not(.ico)").textContent = t("디자인");
  other.title = [t("저장 공간"), t("사용량"), t("화면 언어")].join(" · ");
  other.setAttribute("aria-label", other.title);
  $("#history").setAttribute("aria-label", t("세션"));
  $("#fold-session").setAttribute("aria-label", t("세션 닫기"));
  $("#fold-session").title = t("세션 닫기") + " (" + MOD + "+B)";
  $("#langbtn").dataset.language = t("화면 언어");
  for (const [side, key] of [["l", "세션 목록"], ["r", "검토 패널"]]) {
    const grip = $(".resizer." + side);
    grip.setAttribute("aria-label", t(key));
    grip.title = t(key) + " · " + t("드래그 또는 방향키로 크기 조절 · 두 번 클릭하면 기본 너비");
  }
  chooseInk();
}
setDesign(stash.current||"focus");
matchMedia("(prefers-color-scheme: dark)").addEventListener("change",chooseInk);
new MutationObserver(()=>{if(S.current&&S.detail)decorateWorkspace()}).observe($("#right"),{childList:true});
