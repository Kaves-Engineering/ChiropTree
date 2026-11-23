// Run against the local HTTP server on port 8000. Requires Playwright and Chromium
// (set PLAYWRIGHT_MODULE when it is installed outside the project).
// Checks the species card's "Sources & evidence" panel on desktop and phone:
// it loads only the index and the opened species' file, ranks values from
// best evidence to worst, links Plazi-read values to the species' own
// treatment, and offers a CSV download.
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const assert = require('node:assert/strict');

const STURNIRA = '1005089';   // Sturnira parvidens: HMW (found at link) ... Lamanai key (no link)
const LITURATUS = '1005012';  // Artibeus lituratus: HMW figures are subspecies palmarum's
const EIDOLON = '1004389';    // Eidolon helvum: outside the first preview's countries
const RANK = ['found at link','cited','index link','no page or table','not at link','unpublished','no link'];

async function open(browser, viewport, scheme){
  const page = await browser.newPage({viewport, serviceWorkers:'block', colorScheme:scheme, hasTouch:viewport.width < 621});
  const errors = [], evidence = [];
  page.on('pageerror', e=>errors.push(e.message));
  page.on('request', r=>{ if(/data\/evidence\//.test(r.url())) evidence.push(r.url().replace(/.*data\/evidence\//,'')); });
  await page.goto('http://127.0.0.1:8000/chiroptera-tree.html');
  await page.waitForFunction(()=>typeof luState!=='undefined' && luState.ready && luState.size);
  return {page, errors, evidence};
}

// open a species' card and its panel; on a phone the card is in the drawer
async function panelOf(page, id){
  await page.evaluate(id=>luSelectSpecies(id, true), id);
  await page.waitForSelector('.lu-evidence[data-id="'+id+'"]', {state:'attached', timeout:60000});
  const scope = await page.locator('#lu-drawer.open').count() ? '#lu-drawer ' : '';
  const panel = page.locator(scope+'.lu-evidence[data-id="'+id+'"]').first();
  await panel.scrollIntoViewIfNeeded();
  await panel.locator('summary').first().click();
  await page.waitForFunction(id=>[...document.querySelectorAll('.lu-evidence[data-id="'+id+'"] .lu-ev')]
    .some(d=>d.dataset.filled), id, {timeout:30000});
  return panel;
}

(async()=>{
  const browser = await chromium.launch({headless:true});
  for(const [label, viewport, scheme] of [['desktop', {width:1440, height:1000}, 'dark'], ['phone', {width:390, height:844}, 'light']]){
    const {page, errors, evidence} = await open(browser, viewport, scheme);
    assert.equal(evidence.length, 0, 'nothing fetched before a panel is opened');

    for(const id of [STURNIRA, LITURATUS, EIDOLON]){
      const panel = await panelOf(page, id);
      const groups = await panel.locator('.lu-ev-group').count();
      assert.ok(groups >= 3, `${id}: at least three trait groups (${groups})`);
      // within every group, statuses never get better further down
      const order = await panel.locator('.lu-ev-group').evaluateAll(gs=>gs.map(g=>
        [...g.querySelectorAll('.lu-ev-src')].map(s=>s.querySelector('.lu-ev-st').textContent)));
      for(const statuses of order){
        const ranks = statuses.map(s=>RANK.indexOf(s));
        assert.deepEqual(ranks, [...ranks].sort((a,b)=>a-b), `${id}: sources ranked best evidence first (${statuses})`);
      }
      const over = await page.evaluate(()=>document.documentElement.scrollWidth - document.documentElement.clientWidth);
      assert.ok(over <= 1, `${label}: no horizontal page scroll (${over})`);
    }
    assert.deepEqual(evidence, ['index.json', STURNIRA+'.json', LITURATUS+'.json', EIDOLON+'.json'],
      'the index once, then one file per species opened');

    // Sturnira: HMW found at link and first, the unlinked field key last
    const sturnira = await panelOf(page, STURNIRA);
    const forearm = await sturnira.locator('.lu-ev-group').first().evaluate(g=>
      [...g.querySelectorAll('.lu-ev-src')].map(s=>s.querySelector('.lu-ev-st').textContent));
    assert.equal(forearm[0], 'found at link', 'Sturnira forearm: best evidence first');
    assert.equal(forearm[forearm.length-1], 'no link', 'Sturnira forearm: no link last');
    const deep = await sturnira.locator('a.lu-ev-open').evaluateAll(as=>as.map(a=>a.href));
    assert.ok(deep.some(h=>/tb\.plazi\.org\/GgServer\/xhtml\/[0-9A-F]{32}#:~:text=/.test(h)), 'a Plazi deep link with a text fragment');

    const [download] = await Promise.all([page.waitForEvent('download'), sturnira.locator('.lu-ev-dl[data-fmt="csv"]').click()]);
    assert.equal(download.suggestedFilename(), 'Sturnira_parvidens_sources.csv');

    // the size card links HMW to the species' own treatment, never the
    // Vespertilionidae chapter deposit (Sturnira is a phyllostomid)
    const sizeLinks = await page.locator('.lu-size[data-sci="Sturnira parvidens"] a').evaluateAll(as=>as.map(a=>a.href));
    assert.ok(sizeLinks.some(h=>/tb\.plazi\.org\/GgServer\/xhtml\/[0-9A-F]{32}#:~:text=/.test(h)), 'size card links the treatment');
    assert.ok(!sizeLinks.some(h=>h.includes('zenodo.6397752')), 'size card does not link the Vespertilionidae deposit');

    assert.deepEqual(errors, [], label+': no page errors');
    console.log('chiroptera-tree.html', label, 'evidence PASS', {fetched:evidence.length});
    await page.close();
  }
  await browser.close();
})().catch(e=>{ console.error(e); process.exit(1); });
