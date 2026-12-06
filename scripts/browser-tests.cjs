/* Run against scripts/demo-server.py for synthetic captures. No app dependencies are installed. */
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const origin = 'http://127.0.0.1:8765/api/app';
const out = path.resolve(__dirname, '../docs/screenshots');
fs.mkdirSync(out, {recursive:true});

(async()=>{
  const browser = await chromium.launch({headless:true, channel:'chrome'});
  const context = await browser.newContext({viewport:{width:390,height:844},acceptDownloads:true,locale:'ko-KR'});
  const page = await context.newPage(), errors=[], checks=[];
  page.on('pageerror',e=>errors.push(e.message));
  const ready = async()=>{await page.waitForSelector('main[aria-busy="false"]');};
  const go = async hash=>{await page.goto(origin+hash);await ready();};
  const noOverflow = async label=>{
    const sizes=await page.evaluate(()=>({scroll:document.documentElement.scrollWidth,viewport:innerWidth}));
    assert(sizes.scroll<=sizes.viewport+1,`${label}: overflow ${JSON.stringify(sizes)}`);checks.push(label);
  };
  await go('#settings');await page.selectOption('#department','CSE');
  await ready();
  await page.waitForSelector('#toast', {state:'hidden'});
  await go('#home');
  const sampleTitles = await page.locator('#school-list .notice-item h3').evaluateAll(nodes => nodes.map(node => Array.from(node.childNodes).filter(child => child.nodeType === Node.TEXT_NODE).map(child => child.textContent).join('').trim()));
  assert(sampleTitles.length && sampleTitles.every(title => title.startsWith('[예시]')), 'Start scripts/demo-server.py before taking snapshots');
  for(const width of [360,390,430,768,1280,1440]) {
    await page.setViewportSize({width,height:900});await go('#home');await noOverflow(`home-${width}`);
    assert(await page.locator('#school-list .notice-item').count()>0);
    await page.screenshot({path:path.join(out,`home-${width}.png`),fullPage:true});
  }
  await page.setViewportSize({width:390,height:844});
  await go('#notice?kind=school&page=1');
  const first = await page.locator('.notice-item').evaluateAll(nodes=>nodes.map(n=>n.getAttribute('href')));
  await page.getByRole('link',{name:'다음 페이지',exact:true}).click();await ready();
  assert(page.url().includes('page=2'));
  const second = await page.locator('.notice-item').evaluateAll(nodes=>nodes.map(n=>n.getAttribute('href')));
  assert(first.some(h=>!second.includes(h)));checks.push('school-first-to-second');
  await page.getByRole('link',{name:'이전 페이지',exact:true}).click();await ready();assert(page.url().includes('page=1'));
  const totalText=await page.locator('.list-info').innerText();const total=Number(totalText.match(/\/ (\d+) 페이지/)[1]);
  await go(`#notice?kind=school&page=${total}`);
  assert(await page.getByRole('button',{name:'다음 페이지',exact:true}).isDisabled());
  await page.getByRole('link',{name:'이전 페이지',exact:true}).click();await ready();assert(page.url().includes(`page=${total-1}`));checks.push('last-page-previous');
  await go('#notice?kind=department&page=1');
  assert(await page.locator('.notice-item').count()>0);
  await page.getByRole('link',{name:'다음 페이지',exact:true}).click();await ready();assert(page.url().includes('page=2'));checks.push('department-pagination');
  await go('#notice?kind=school&page=1');
  await page.getByRole('searchbox').fill('장학');await page.getByRole('button',{name:'검색',exact:true}).click();await ready();
  const titles=await page.locator('.notice-item h3').allTextContents();assert(titles.length>0 && titles.every(t=>t.includes('장학')));
  const searchUrl=page.url();await page.locator('.notice-item').first().click();await ready();
  assert(await page.locator('.article').count());await page.getByRole('link',{name:'목록으로',exact:true}).click();await ready();
  assert.equal(page.url(),searchUrl);assert.equal(await page.getByRole('searchbox').inputValue(),'장학');checks.push('search-and-detail-back-state');
  await go('#detail?article=%2Fbbs%2Fdemo%2F900%2F900003%2FartclView.do');
  assert.equal(await page.locator('.attachment').count(),3);
  for(const width of [360,390,430,768,1280]) {
    await page.setViewportSize({width,height:900});await noOverflow(`detail-${width}`);
    await page.screenshot({path:path.join(out,`detail-${width}.png`),fullPage:true});
  }
  const downloadPromise=page.waitForEvent('download');await page.locator('[data-download]').first().click();
  const download=await downloadPromise;const name=download.suggestedFilename();assert(name === '예시 장학 신청서.pdf');
  const downloadFolder=path.resolve(__dirname,'../server/downloads');fs.mkdirSync(downloadFolder,{recursive:true});
  const saved=path.join(downloadFolder,'browser-'+name);await download.saveAs(saved);
  const bytes=fs.readFileSync(saved);assert.equal(bytes.subarray(0,5).toString(),'%PDF-');checks.push(`browser-korean-download-${bytes.length}-bytes`);
  await go('#menu');assert.equal(await page.locator('.menu-card').count(),5);checks.push('demo-weekly-menu');
  await page.route('**/api/NoticePage*',route=>route.fulfill({status:502,contentType:'application/json',body:JSON.stringify({error:'테스트: 학교 서버 연결 실패'})}));
  await page.reload();await ready();
  await go('#notice?kind=school&page=1&q=error-case');assert((await page.locator('#notice-results').innerText()).includes('학교 서버 연결 실패'));checks.push('api-error-state');
  await page.unroute('**/api/NoticePage*');
  await page.route('**/api/NoticePage*',route=>route.fulfill({contentType:'application/json',body:JSON.stringify({items:[],page:1,total_pages:1,total_count:0,has_previous:false,has_next:false,updated_at:new Date().toISOString()})}));
  await go('#notice?kind=school&page=1&q=empty-case');assert((await page.locator('#notice-results').innerText()).includes('검색 결과가 없어요'));checks.push('empty-state');
  await page.unroute('**/api/NoticePage*');
  // Stress the real responsive renderer with already-sanitized semantic HTML.
  await page.route('**/api/NoticeDetail*',route=>route.fulfill({contentType:'application/json',body:JSON.stringify({title:'긴 본문과 표 반응형 검증',date:'2026.10.25',author:'테스트',source_url:'https://www.dongyang.ac.kr',attachments:[],html:`<p>${'https://example.org/'+ 'longurl'.repeat(80)}</p><div class="table-scroll" tabindex="0"><table><tr>${'<td>아주 긴 표의 내용</td>'.repeat(15)}</tr></table></div><img src="/api/test-image.svg" alt="비율 검증 이미지">`})}));
  await page.route('**/api/test-image.svg',route=>route.fulfill({contentType:'image/svg+xml',body:'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="600"><rect width="1200" height="600" fill="#dce7ff"/></svg>'}));
  for(const width of [360,390,430,768,1280]) {
    await page.setViewportSize({width,height:900});await go(`#detail?article=layout-${width}`);await noOverflow(`table-image-longurl-${width}`);
    assert(await page.locator('.table-scroll').evaluate(el=>el.scrollWidth>el.clientWidth));
    const ratio=await page.locator('.article img').evaluate(el=>el.getBoundingClientRect().width/el.getBoundingClientRect().height);assert(Math.abs(ratio-2)<.01);
  }
  await page.unroute('**/api/NoticeDetail*');
  await go('#settings');await page.selectOption('#theme','dark');assert.equal(await page.locator('html').getAttribute('data-theme'),'dark');
  await page.screenshot({path:path.join(out,'settings-dark-1280.png'),fullPage:true});checks.push('dark-mode');
  assert.deepEqual(errors,[]);
  const savedRelative=path.relative(path.resolve(__dirname,'..'),saved).split(path.sep).join('/');
  fs.writeFileSync(path.resolve(__dirname,'../docs/browser-test-results.json'),JSON.stringify({checks,errors,download:{name,bytes:bytes.length,saved:savedRelative}},null,2)+'\n');
  console.log(JSON.stringify({passed:checks.length,checks,errors},null,2));
  await browser.close();
})().catch(error=>{console.error(error);process.exit(1);});
