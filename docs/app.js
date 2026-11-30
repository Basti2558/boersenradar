(() => {
  'use strict';
  const $ = (id) => document.getElementById(id);
  const url = new URL(location.href);
  let demo = url.searchParams.has('demo');
  let currentData = null;
  let filter = 'all';
  let sort = 'drop';
  let search = '';
  let favorites = new Set();
  try { favorites = new Set(JSON.parse(localStorage.getItem('boersenradar-favorites') || '[]')); } catch (_) {}

  function fmt(num, max = 2) {
    return Number(num).toLocaleString('de-DE', {minimumFractionDigits: max === 0 ? 0 : 2, maximumFractionDigits: max});
  }
  function dateTime(str) {
    if (!str) return 'Noch keine Kursprüfung';
    const d = new Date(str);
    return isNaN(d.getTime()) ? 'Unbekannter Zeitpunkt' : 'Letzte Prüfung: ' + d.toLocaleString('de-DE', {dateStyle:'medium', timeStyle:'short', timeZone:'Europe/Berlin'}) + ' Uhr';
  }
  function element(tag, className, text) {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (text !== undefined) el.textContent = text;
    return el;
  }
  function safeLink(url) {
    try { const u = new URL(url); return ['http:','https:'].includes(u.protocol) ? u.href : '#'; }
    catch (_) {return '#';}
  }
  function renderNotice(data) {
    const node = $('notice');
    node.hidden = false;
    node.replaceChildren();
    if (demo) {
      node.className='notice demo';
      node.append(element('span','', 'ⓘ'));
      const copy=element('div'); copy.append(element('b','', 'Demomodus – erfundene Beispielkurse')); copy.append(element('p','', 'Diese Daten sind nur eine Vorschau. Sie werden nicht live überwacht.'));
      node.append(copy);
      const btn=element('button','inline-action','Echte Daten laden');
      btn.addEventListener('click',()=>{demo=false;history.replaceState(null,'',location.pathname);load();}); node.append(btn);
      return;
    }
    if (data.status === 'ok' && !data.errors?.length) {node.hidden=true;return;}
    node.hidden=false;
    node.className=data.status==='error'?'notice error':'notice';
    node.append(element('span','', 'ⓘ'));
    const copy=element('div');
    const incomplete = data.status==='setup';
    copy.append(element('b','', incomplete?'Einrichtung erforderlich':data.status==='partial'?'Einige Kursdaten fehlen':'Kursprüfung derzeit fehlgeschlagen'));
    copy.append(element('p','', incomplete?'Starte den Scanner über GitHub Actions. Bis dahin kannst du die Demo ansehen.':(data.errors?.[0] || 'Versuche später, die Daten erneut zu laden.')));
    node.append(copy);
    const btn=element('button','inline-action', 'Demo ansehen');
    btn.addEventListener('click',()=>{demo=true;history.replaceState(null,'','?demo=1');load();});node.append(btn);
  }
  function render(data) {
    currentData=data;
    renderNotice(data);
    const quotes=Array.isArray(data.quotes)?data.quotes:[];
    const threshold=Number(data.threshold_percent ?? -15);
    const drops=quotes.filter(q => !q.stale && q.change_percent<=threshold);
    $('count-all').textContent = data.watchlist_count ?? quotes.length;
    $('count-drops').textContent=drops.length;
    $('count-alerts').textContent=(data.recent_alerts||[]).length;
    $('threshold').textContent=fmt(threshold,0)+' %';
    $('filter-count').textContent=drops.length;
    $('updated').textContent=dateTime(data.updated_at);
    $('data-source').textContent=data.source || 'Kurse möglicherweise verzögert';
    $('watchlist-info').textContent=`${quotes.length} Kurse geladen · Quelle: ${demo?'Demodaten':'Yahoo Finance'}`;
    const status=$('status-text').parentNode;
    status.className='live-indicator'+(data.status==='ok'||demo?' is-live':data.status==='error'?' is-error':'');
    $('status-text').textContent=demo?'Demo':data.status==='ok'?'Letzte Prüfung erfolgt':data.status==='partial'?'Teilweise verfügbar':data.status==='error'?'Datenfehler':'Nicht eingerichtet';
    renderQuotes();
    renderAlerts();
  }
  function renderQuotes() {
    const list=$('stock-list');
    list.replaceChildren();
    if (!currentData) return;
    const threshold=Number(currentData.threshold_percent ?? -15);
    let quotes=[...(currentData.quotes||[])].filter(q=>{
      if (search && !(`${q.name} ${q.symbol}`.toLowerCase().includes(search))) return false;
      if (filter==='drops') return !q.stale && q.change_percent <= threshold;
      if (filter==='favorites') return favorites.has(q.symbol);
      return true;
    });
    quotes.sort((a,b)=>sort==='name'?a.name.localeCompare(b.name):sort==='rise'?b.change_percent-a.change_percent:a.change_percent-b.change_percent);
    if (!quotes.length) {
      const box=element('div','empty-state');box.append(element('div','empty-icon','⌁'));
      box.append(element('h3','',currentData.status==='setup'?'Warte auf die erste Kursprüfung':'Keine passenden Aktien'));
      box.append(element('p','', currentData.status==='setup'?'Starte den Scanner oder öffne die Demo.':'Ändere deine Suche oder den Filter.'));
      list.append(box);return;
    }
    for (const row of quotes) {
      const isDrop=!row.stale&&row.change_percent<=threshold;
      const card=element('article','stock-card'+(isDrop?' is-drop':''));
      const top=element('div','stock-top');
      top.append(element('div','ticker-icon',row.symbol.slice(0,3).replace('.','')));
      const names=element('div');names.append(element('div','ticker-name',row.name));names.append(element('div','ticker-symbol',row.symbol+' · '+(row.market==='DE'?'Deutschland':'USA')));top.append(names);
      const price=element('div','stock-price');price.append(element('strong','',fmt(row.price)+' '+row.currency));price.append(element('span','',row.stale?'Veralteter Kurs':'Handelstag: '+row.session_date));top.append(price);
      card.append(top);
      const bottom=element('div','stock-bottom');
      bottom.append(element('span','change-pill'+(row.change_percent<0?' negative':''),(row.change_percent>0?'+':'')+fmt(row.change_percent)+' %'));
      const actions=element('div','mini-actions');
      const detail=element('a','detail-link','Kurs / Nachrichten');detail.href=safeLink(row.url);detail.target='_blank';detail.rel='noopener noreferrer';actions.append(detail);
      const fav=element('button','fav'+(favorites.has(row.symbol)?' active':''),favorites.has(row.symbol)?'★':'☆');fav.setAttribute('aria-label','Merkliste: '+row.name);
      fav.addEventListener('click',()=>{favorites.has(row.symbol)?favorites.delete(row.symbol):favorites.add(row.symbol);try{localStorage.setItem('boersenradar-favorites',JSON.stringify([...favorites]));}catch(_){}renderQuotes();});
      actions.append(fav);bottom.append(actions);card.append(bottom);list.append(card);
    }
  }
  function renderAlerts() {
    const container=$('alert-feed');container.replaceChildren();
    const alerts=currentData?.recent_alerts||[];
    if (!alerts.length) {container.append(element('p','muted','Noch keine versendeten Alarme.'));return;}
    for (const alert of alerts.slice(0,8)) {
      const entry=element('div','alert-entry');
      const left=element('div');left.append(element('strong','',alert.name+' ('+alert.symbol+')'));
      left.append(element('span','',alert.session_date));entry.append(left);
      entry.append(element('b','',fmt(alert.change_percent)+' %'));container.append(entry);
    }
  }
  async function load() {
    $('refresh').disabled=true;
    try {
      const path=demo?'./demo.json':'./data.json';
      const response=await fetch(path+'?v='+Date.now(),{cache:'no-store'});
      if(!response.ok) throw new Error('HTTP '+response.status);
      const json=await response.json();
      render(json);
    } catch (e) {
      render({status:'error',quotes:[],recent_alerts:[],watchlist_count:0,threshold_percent:-15,errors:['Konnte Daten nicht laden: '+e.message]});
    } finally {$('refresh').disabled=false;}
  }
  $('refresh').addEventListener('click',load);
  $('search').addEventListener('input',e=>{search=e.target.value.toLowerCase().trim();renderQuotes();});
  $('sort').addEventListener('change',e=>{sort=e.target.value;renderQuotes();});
  document.querySelectorAll('.chip').forEach(btn=>btn.addEventListener('click',()=>{
    filter=btn.dataset.filter;document.querySelectorAll('.chip').forEach(c=>c.classList.toggle('active',c===btn));renderQuotes();
  }));
  $('demo-btn').addEventListener('click',()=>{demo=true;history.replaceState(null,'','?demo=1');load();});
  if('serviceWorker' in navigator) navigator.serviceWorker.register('./sw.js').catch(()=>{});
  load();
})();
