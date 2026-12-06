'use strict';
const $ = (s, root = document) => root.querySelector(s);
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const paths = {home:'M3 10 12 3l9 7v10a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1Z',notice:'M5 3h14v18H5ZM8 7h8M8 11h8M8 15h5',menu:'M4 3v7a3 3 0 0 0 6 0V3M7 3v18M18 3c-3 3-4 7-1 9h3M20 3v18',settings:'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8ZM9 3l-1 3-3 1-2 4 2 3v3l4 3h5l4-3v-3l2-3-2-4-3-1-1-3Z',arrow:'m9 5 7 7-7 7',refresh:'M20 7v5h-5M4 17v-5h5M5 8a8 8 0 0 1 13-3l2 3M4 16l2 3a8 8 0 0 0 13-3',download:'M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5',calendar:'M5 5h14v16H5ZM8 3v4m8-4v4M5 10h14',external:'M14 3h7v7m0-7L10 14M10 3H3v18h18v-7',back:'m14 5-7 7 7 7'};
const icon = name => `<svg aria-hidden="true" viewBox="0 0 24 24"><path d="${paths[name] || paths.notice}"/></svg>`;
document.querySelectorAll('[data-icon]').forEach(el => { el.innerHTML = icon(el.dataset.icon); });
const storage = {get(key, fallback=''){try{return localStorage.getItem(key) ?? fallback;}catch{return fallback;}},set(key,value){try{localStorage.setItem(key,value);}catch{}}};
const initialTheme = storage.get('theme', 'system');
if (initialTheme !== 'system') document.documentElement.dataset.theme = initialTheme;
let dept = storage.get('dept');
let departments = [];
let serial = 0;
let currentFiles = [];
const cache = new Map(), inflight = new Map(), scrollPositions = new Map();
let previousHash = location.hash;
const today = () => new Intl.DateTimeFormat('sv-SE', {timeZone:'Asia/Seoul'}).format(new Date());
const dateText = value => value ? new Intl.DateTimeFormat('ko-KR', {month:'long',day:'numeric',weekday:'short',timeZone:'Asia/Seoul'}).format(new Date(`${value}T12:00:00+09:00`)) : '';
const timeText = value => value ? new Intl.DateTimeFormat('ko-KR', {month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit',timeZone:'Asia/Seoul'}).format(new Date(value)) : '';
const updateText = value => `원본 확인 ${timeText(value)} · 목록 캐시 최대 2분`;
function toast(message, error=false) {const el=$('#toast');el.textContent=message;el.setAttribute('role',error?'alert':'status');el.hidden=false;clearTimeout(toast.timer);toast.timer=setTimeout(()=>{el.hidden=true;},6000);}
async function api(endpoint, force=false) {
  const url=`/api/${endpoint}`, hit=cache.get(url);
  if(!force && hit && Date.now()-hit.time<120000) return hit.value;
  if(inflight.has(url)) return inflight.get(url);
  const request=(async()=>{
    for(let attempt=0;attempt<2;attempt++) {
      const controller=new AbortController(), timer=setTimeout(()=>controller.abort(),25000);
      try {
        const response=await fetch(url,{signal:controller.signal,cache:'no-store'});
        const data=await response.json();
        if(!response.ok) {const err=new Error(data.error || `서버 오류 (${response.status})`);err.status=response.status;throw err;}
        cache.set(url,{value:data,time:Date.now()});if(cache.size>100)cache.delete(cache.keys().next().value);
        return data;
      } catch(err) {
        if(attempt===1 || err.status && err.status<500) throw new Error(err.name==='AbortError'?'응답 시간이 초과되었습니다. 다시 시도해 주세요.':err.message);
      } finally {clearTimeout(timer);}
    }
  })();
  inflight.set(url,request);
  try{return await request;}finally{inflight.delete(url);}
}
function route() {const [view='home',query='']=(location.hash.slice(1)||'home').split('?');return {view,params:new URLSearchParams(query)};}
function noticeHash(kind='school', page=1, q='') {const p=new URLSearchParams({kind,page:String(page)});if(q)p.set('q',q);return `#notice?${p}`;}
function noticeEndpoint(kind='school',page=1,q='') {return `NoticePage?${new URLSearchParams({kind,dept_code:kind==='department'?dept:'',page:String(page),q})}`;}
function detailHash(item) {return `#detail?${new URLSearchParams({article:new URL(item.link).pathname,back:location.hash||'#home'})}`;}
const heading=(eyebrow,title,subtitle,action='')=>`<div class="page-heading"><div><p class="eyebrow">${eyebrow}</p><h1>${esc(title)}</h1><p class="subheading">${esc(subtitle)}</p></div>${action}</div>`;
const refreshButton=()=>`<button class="button" data-action="refresh" aria-label="현재 화면 새로고침">${icon('refresh')}새로고침</button>`;
const skeleton=()=>`<div class="skeleton" role="status" aria-label="정보를 불러오는 중">${Array.from({length:3},()=>'<div class="skeleton-item"><div class="line"></div><div class="line short"></div></div>').join('')}</div>`;
const empty=(title, message, action='')=>`<div class="empty"><h3>${esc(title)}</h3><p>${esc(message)}</p>${action}</div>`;
const failure=err=>empty('정보를 불러오지 못했어요',err.message,refreshButton());
function itemsHtml(items) {return items.map(item=>`<a class="notice-item" href="${esc(detailHash(item))}"><h3>${item.is_pinned?'<span class="badge">고정</span>':''}${esc(item.title)}</h3><div class="notice-meta"><time>${esc(item.date)}</time><span>${esc(item.author)}</span></div></a>`).join('');}
function homePanel(kind, title) {return `<section class="panel" aria-labelledby="${kind}-heading"><div class="panel-header"><h2 class="panel-title" id="${kind}-heading">${icon('notice')}${title}</h2><a class="small-link" href="${noticeHash(kind)}">전체 보기 ${icon('arrow')}</a></div><div id="${kind}-list">${skeleton()}</div></section>`;}
async function home(token, force) {
  $('#content').innerHTML=heading('YOUR CAMPUS, AT A GLANCE','학교생활, 한눈에.','오늘의 학식부터 놓치면 안 되는 공지까지.',`<span class="date-chip">${icon('calendar')}${dateText(today())}</span>`)+`<div class="hero"><section class="today-card" id="today-menu">${skeleton()}</section><section class="hero-info"><div><p class="eyebrow">CAMPUS SHORTCUTS</p><h2>필요한 정보로 바로 가기</h2><p>내 학과의 소식도 함께 확인하세요.</p></div><div class="quick-links"><a class="quick-link" href="${noticeHash('school')}">${icon('notice')}대학 공지</a><a class="quick-link" href="${dept?noticeHash('department'):'#settings'}">${icon('settings')}${dept?'내 학과 공지':'내 학과 선택'}</a></div></section></div><div class="section-grid">${homePanel('school','대학 공지')}${homePanel('department','내 학과 소식')}</div><p class="source-note">정보를 다시 확인하려면 ${refreshButton()}</p>`;
  const menuTask=api(`MenuPage?date=${today()}`,force).then(data=>{
    if(token!==serial)return;
    const item=data.items.find(i=>i.date===today());
    $('#today-menu').innerHTML=`<div class="card-kicker">${icon('menu')}TODAY’S MENU <span class="badge">오늘</span></div><h2>${item?.menu?'오늘은 맛있는 한 끼': '오늘의 식단 안내'}</h2><p class="meal-text">${esc(item?.menu || '학교에서 오늘의 식단을 제공하지 않았어요.')}</p><div class="card-bottom"><span>${esc(item?.meal || dateText(today()))}</span><a class="small-link" href="#menu">주간 식단 ${icon('arrow')}</a></div><p class="source-note">원본 확인 ${esc(timeText(data.updated_at))}</p>`;
  }).catch(err=>{if(token===serial)$('#today-menu').innerHTML=failure(err);});
  const jobs=['school','department'].map(async kind=>{
    if(kind==='department'&&!dept){$(`#${kind}-list`).innerHTML=empty('내 학과를 선택해 주세요','설정하면 학과 공지를 함께 볼 수 있어요.','<a class="button primary" href="#settings">학과 선택하기</a>');return;}
    try {const data=await api(noticeEndpoint(kind),force);if(token!==serial)return;const recent=[...data.items].sort((a,b)=>b.date.localeCompare(a.date)||Number(b.id)-Number(a.id));$(`#${kind}-list`).innerHTML=(recent.length?itemsHtml(recent.slice(0,4)):empty('등록된 공지가 없어요','새 소식이 올라오면 이곳에서 확인하세요.'))+`<p class="panel-status">${esc(updateText(data.updated_at))}</p>`;}
    catch(err){if(token===serial)$(`#${kind}-list`).innerHTML=failure(err);}
  });
  await Promise.allSettled([menuTask,...jobs]);
}
async function notice(params,token,force) {
  const kind=params.get('kind')==='department'?'department':'school';
  const page=Math.max(1,Math.min(10000,Number.parseInt(params.get('page')||'1',10)||1));
  const query=(params.get('q')||'').slice(0,100);
  $('#content').innerHTML=heading('CAMPUS NOTICES','공지사항',kind==='department'?(departments.find(d=>d.code===dept)?.name||'학과 소식을 확인하세요.'):'학교의 새로운 소식과 중요한 안내를 확인하세요.')+`<div class="toolbar"><div class="tabs" aria-label="공지 게시판"><a class="${kind==='school'?'active':''}" href="${noticeHash('school')}" ${kind==='school'?'aria-current="page"':''}>대학 공지</a><a class="${kind==='department'?'active':''}" href="${noticeHash('department')}" ${kind==='department'?'aria-current="page"':''}>학과 공지</a></div>${refreshButton()}<form id="search-form" class="search" role="search"><input name="q" value="${esc(query)}" aria-label="공지사항 제목 검색" placeholder="제목으로 공지 검색" maxlength="100" type="search"><button class="button primary" type="submit">검색</button></form></div><section class="panel notice-list" id="notice-results" aria-label="공지사항 목록">${skeleton()}</section><div id="pagination"></div>`;
  if(kind==='department'&&!dept){$('#notice-results').innerHTML=empty('학과 선택이 필요해요','설정에서 학과를 선택해 주세요.','<a class="button primary" href="#settings">학과 선택</a>');return;}
  try {
    const data=await api(noticeEndpoint(kind,page,query),force);if(token!==serial)return;
    $('#notice-results').innerHTML=`<div class="list-info"><span>${query?`“${esc(query)}” 검색 결과`:'최신순 · 고정 공지 먼저'}${data.total_count!==null?` · ${Number(data.total_count).toLocaleString()}개`:''}</span><span>${data.page} / ${data.total_pages} 페이지</span></div>`+(data.items.length?itemsHtml(data.items):empty('검색 결과가 없어요',query?'다른 제목으로 다시 검색해 보세요.':'등록된 공지사항이 없습니다.'))+`<p class="panel-status">${esc(updateText(data.updated_at))}</p>`;
    const start=Math.max(1,Math.min(page-2,data.total_pages-4)), pages=[];
    for(let p=start;p<=Math.min(data.total_pages,start+4);p++)pages.push(`<a href="${esc(noticeHash(kind,p,query))}" class="${p===page?'current ':''}${Math.abs(p-page)>1?'outer-page':''}" ${p===page?'aria-current="page"':''} aria-label="${p}페이지">${p}</a>`);
    $('#pagination').innerHTML=`<nav class="pagination" aria-label="공지사항 페이지">${data.has_previous?`<a href="${esc(noticeHash(kind,page-1,query))}" aria-label="이전 페이지">이전</a>`:'<button disabled aria-label="이전 페이지">이전</button>'}${pages.join('')}${data.has_next?`<a href="${esc(noticeHash(kind,page+1,query))}" aria-label="다음 페이지">다음</a>`:'<button disabled aria-label="다음 페이지">다음</button>'}</nav><form id="page-form" class="page-jump"><label for="jump">페이지 이동</label><input id="jump" name="page" type="number" inputmode="numeric" min="1" max="${data.total_pages}" value="${page}" required aria-label="이동할 페이지"><span>/ ${data.total_pages}</span><button class="button" type="submit">이동</button></form>`;
  } catch(err){if(token===serial)$('#notice-results').innerHTML=failure(err);}
}
async function detailView(params,token,force) {
  const path=params.get('article')||'', proposed=params.get('back')||'#notice';
  const back=/^#(notice|home)(\?|$)/.test(proposed)?proposed:'#notice';
  $('#content').innerHTML=`<div class="back-row"><a class="button" href="${esc(back)}">${icon('back')}목록으로</a>${refreshButton()}</div><article class="panel" id="detail">${skeleton()}</article>`;
  try {
    const data=await api(`NoticeDetail?${new URLSearchParams({article:path})}`,force);if(token!==serial)return;
    currentFiles=data.attachments.map(file=>({...file,article:path}));
    $('#detail').innerHTML=`<header class="detail-heading"><p class="eyebrow">CAMPUS NOTICE</p><h1>${esc(data.title)}</h1><div class="notice-meta"><time>${esc(data.date)}</time><span>${esc(data.author)}</span><a href="${esc(data.source_url)}" target="_blank" rel="noopener noreferrer" class="small-link">원본 게시글 ${icon('external')}</a></div></header><div class="article" id="article-body"></div><section class="attachments"><h2>첨부파일 <span class="badge">${data.attachments.length}</span></h2>${currentFiles.length?currentFiles.map((file,i)=>`<div class="attachment"><span class="file-type">${esc(file.type)}</span><div class="file-name">${esc(file.name)}<small>${file.size?`${Math.round(file.size/1024)} KB`:'파일 크기는 다운로드 후 확인할 수 있어요'}</small></div><button class="button" data-download="${i}">${icon('download')}다운로드</button></div>`).join(''):'<p class="source-note">첨부파일이 없는 공지입니다.</p>'}</section>`;
    // Only the server's allowlisted HTML is inserted. CSP forbids inline scripts/events.
    $('#article-body').innerHTML=data.html;
  }catch(err){if(token===serial)$('#detail').innerHTML=failure(err);}
}
async function menuView(params,token,force) {
  const selected=/^\d{4}-\d{2}-\d{2}$/.test(params.get('date')||'')?params.get('date'):today();
  $('#content').innerHTML=heading('CAMPUS DINING','이번 주, 맛있는 한 끼','학교에서 제공한 날짜와 메뉴를 그대로 전해 드려요.',refreshButton())+`<div class="menu-controls"><label>날짜 선택 <input type="date" id="menu-date" value="${esc(selected)}" aria-label="식단 조회 날짜"></label><span class="source-note">제공되지 않은 식사 정보는 표시하지 않습니다.</span></div><div id="menus" class="menu-grid">${skeleton()}</div><p class="source-note" id="menu-status"></p>`;
  try {const data=await api(`MenuPage?date=${selected}`,force);if(token!==serial)return;$('#menus').innerHTML=data.items.length?data.items.map(item=>`<section class="panel menu-card ${item.date===today()?'today':''}"><p class="menu-date">${esc(item.date||'날짜 정보 없음')}${item.date===today()?'<span class="badge">오늘</span>':''}</p><h2>${esc(item.day)}요일</h2>${item.meal?`<p class="meal-label">${esc(item.meal)}</p>`:''}<p class="meal-text ${item.menu?'':'subheading'}">${esc(item.menu||'등록된 식단이 없습니다.')}</p></section>`).join(''):empty('식단 정보가 없어요','학교에서 아직 식단을 제공하지 않았습니다.');$('#menu-status').innerHTML=`원본 확인 ${esc(timeText(data.updated_at))} · 캐시 최대 10분 · <a href="${esc(data.source_url)}" target="_blank" rel="noopener noreferrer">학교 식단표 열기</a>`;}
  catch(err){if(token===serial)$('#menus').innerHTML=failure(err);}
}
function settings() {
  $('#content').innerHTML=heading('MY CAMPUS','내 캠퍼스 설정','나에게 필요한 소식이 더 가까워지도록.')+`<div class="panel settings-panel"><section><label for="department">내 학과</label><p>선택한 학과는 이 기기에 저장됩니다.</p><select id="department"><option value="">학과를 선택해 주세요</option>${departments.map(d=>`<option value="${esc(d.code)}" ${d.code===dept?'selected':''}>${esc(d.name)}</option>`).join('')}</select>${!departments.length?'<p class="error">학과 목록을 불러오지 못했습니다.</p>':''}</section><section><label for="theme">화면 테마</label><p>시스템 설정을 따르거나 편한 테마를 직접 선택하세요.</p><select id="theme"><option value="system">시스템 설정</option><option value="light">라이트 모드</option><option value="dark">다크 모드</option></select></section><section><h2>정보 안내</h2><p>학교 공식 앱이 아닌 정보 모아보기 서비스입니다. 로그인이나 학번을 요구하지 않습니다. 학과 공지의 공개 범위와 명칭은 학교 원본을 따릅니다.</p><a class="button" href="https://www.dongyang.ac.kr" target="_blank" rel="noopener noreferrer">학교 홈페이지 ${icon('external')}</a></section></div>`;
  $('#theme').value=storage.get('theme','system');
}
async function render(force=false) {
  const token=++serial, {view,params}=route();currentFiles=[];
  document.querySelectorAll('[data-nav]').forEach(a=>{const active=a.dataset.nav===(view==='detail'?'notice':view);a.classList.toggle('active',active);if(active)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');});
  $('#dept-shortcut').firstChild.textContent=departments.find(d=>d.code===dept)?.name||'학과 선택 ';
  $('#content').setAttribute('aria-busy','true');
  if(view==='notice')await notice(params,token,force);else if(view==='detail')await detailView(params,token,force);else if(view==='menu')await menuView(params,token,force);else if(view==='settings')settings();else await home(token,force);
  if(token===serial){$('#content').setAttribute('aria-busy','false');const pos=scrollPositions.get(location.hash)||0;window.scrollTo(0,pos);}
}
document.addEventListener('submit',event=>{
  if(event.target.id==='search-form'){event.preventDefault();location.hash=noticeHash(route().params.get('kind')||'school',1,new FormData(event.target).get('q').trim());}
  if(event.target.id==='page-form'){event.preventDefault();const p=route().params;location.hash=noticeHash(p.get('kind')||'school',Number(new FormData(event.target).get('page')),p.get('q')||'');}
});
document.addEventListener('change',event=>{
  if(event.target.id==='department'){dept=event.target.value;storage.set('dept',dept);cache.clear();render();toast('학과 설정을 저장했어요.');}
  if(event.target.id==='theme'){const theme=event.target.value;storage.set('theme',theme);if(theme==='system')delete document.documentElement.dataset.theme;else document.documentElement.dataset.theme=theme;}
  if(event.target.id==='menu-date')location.hash=`#menu?date=${event.target.value}`;
});
document.addEventListener('click',async event=>{
  const refresh=event.target.closest('[data-action="refresh"]');if(refresh){refresh.disabled=true;try{await render(true);}finally{if(refresh.isConnected)refresh.disabled=false;}return;}
  const button=event.target.closest('[data-download]');if(!button)return;
  const file=currentFiles[Number(button.dataset.download)];if(!file)return;
  button.disabled=true;button.textContent='다운로드 중…';
  const controller=new AbortController(), timer=setTimeout(()=>controller.abort(),60000);
  try {
    const response=await fetch(`/api/DownloadAttachment?${new URLSearchParams({article:file.article,file_id:file.id})}`,{signal:controller.signal});
    if(!response.ok){let message='파일을 다운로드하지 못했습니다.';try{message=(await response.json()).error||message;}catch{}throw new Error(message);}
    const blob=await response.blob();if(!blob.size)throw new Error('비어 있는 파일을 받았습니다.');
    const url=URL.createObjectURL(blob), anchor=document.createElement('a');anchor.href=url;anchor.download=file.name;document.body.append(anchor);anchor.click();anchor.remove();setTimeout(()=>URL.revokeObjectURL(url),60000);toast('다운로드를 시작했어요. 브라우저 다운로드 목록에서 확인하세요.');
  }catch(err){toast(err.name==='AbortError'?'다운로드 시간이 초과되었습니다. 다시 시도해 주세요.':err.message,true);}
  finally{clearTimeout(timer);button.disabled=false;button.innerHTML=icon('download')+'다운로드';}
});
window.addEventListener('hashchange',()=>{scrollPositions.set(previousHash,window.scrollY);previousHash=location.hash;render().then(()=>$('#content').focus({preventScroll:true}));});
api('Departments').then(data=>{departments=data;if(route().view==='settings')settings();$('#dept-shortcut').firstChild.textContent=departments.find(d=>d.code===dept)?.name||'학과 선택 ';}).catch(()=>{});
render();
