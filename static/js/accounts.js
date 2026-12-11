/* Broker cash is a display aggregate. This journal never places orders. */
let connected=null, selectedAccount=null, entryId=crypto.randomUUID(), accountsBusy=false, accountsRefreshPending=false;
const cashLabel=(value,currency)=>Number.isFinite(value)?`${currency} ${num(value)}`:'Unavailable';
const portfolioField=(value,currency)=>Number.isFinite(value)?cashLabel(value,currency):'Unavailable';
const tableCell=value=>`<td>${esc(value==null||value===''?'Unavailable':value)}</td>`;
const pnlCell=(value,currency)=>`<td style="color:${Number.isFinite(value)?value<0?'#B3402F':'#1E7B4F':'#5B6478'}">${esc(portfolioField(value,currency))}</td>`;
const metricValue=(label,value,currency)=>label.includes('P&amp;L')&&Number.isFinite(value)?`${value>0?'+':''}${cashLabel(value,currency)}`:portfolioField(value,currency);
function chooseAccount(key) {
  selectedAccount=key;
  $('#journal-close').hidden=true;
  $('#journal-entry').reset();entryId=crypto.randomUUID();
  renderConnected();refreshJournal();
}
function renderConnected() {
  if(!connected)return;
  $('#paper-unlock').hidden=!!connected.control_access;
  $('#connected-totals').innerHTML=['DEMO','LIVE'].map(mode=>{
    const group=connected.groups[mode];
    const originals=group?Object.entries(group.by_currency).map(([c,v])=>cashLabel(v,c)).join(' + '):'No connected accounts';
    return `<article class="portfolio-metric"><span>${mode==='DEMO'?'Combined demo available funds':'Real-money available funds'}</span><strong>${group?cashLabel(group.zar_total,'ZAR'):'Not connected'}</strong><small>${esc(originals)}</small>${group&&!group.complete?'<small>Incomplete: missing balance or dated FX. No total guessed.</small>':''}</article>`;
  }).join('');
  const sb=connected.connections.find(x=>x.broker==='Standard Bank');
  const sbAccount=connected.accounts.find(x=>x.broker==='Standard Bank'&&x.environment==='LIVE');
  const sbTab=sbAccount?'':`<button role="tab" aria-selected="${selectedAccount==='standard-bank'}" data-account="standard-bank">Standard Bank · ${esc(sb?.state||'UNAVAILABLE')}</button>`;
  $('#connected-tabs').innerHTML=connected.accounts.map(a=>`<button role="tab" aria-selected="${a.key===selectedAccount}" data-account="${esc(a.key)}">${esc(a.broker)} · ${esc(a.environment)} · …${esc(a.account_id.slice(-3))}</button>`).join('')+sbTab;
  $('#connected-tabs').querySelectorAll('button').forEach(b=>b.onclick=()=>chooseAccount(b.dataset.account));
  const a=connected.accounts.find(x=>x.key===selectedAccount);
  const isStandardBank=a?.broker==='Standard Bank';
  const standard=isStandardBank?a.portfolio:null;
  const rows=(standard?.positions?.rows)||[];
  const positionFreshness=standard?.positions?.freshness||standard?.freshness;
  const actualPositions=rows.length?`${standard.positions.state!=='AVAILABLE'||positionFreshness==='STALE'?'<p class="unavailable">Last-known positions; current position collection is incomplete or stale.</p>':''}<table class="portfolio-table"><thead><tr>${['Instrument / contract','Type','Direction','Quantity','Entry','Current','P&amp;L','Stop','Target','Status'].map(x=>`<th>${x}</th>`).join('')}</tr></thead><tbody>${rows.map(p=>`<tr>${tableCell([p.instrument_id||p.instrument_name,p.contract_id,p.contract_expiry].filter(Boolean).join(' · '))}${tableCell(p.instrument_type)}${tableCell(p.direction)}${tableCell(p.quantity)}${tableCell(Number.isFinite(p.entry_price)?`${p.currency||a.account_currency||''} ${num(p.entry_price)}${p.price_unit?` ${p.price_unit}`:''}`:'Unavailable')}${tableCell(Number.isFinite(p.current_price)?`${p.currency||a.account_currency||''} ${num(p.current_price)}${p.price_unit?` ${p.price_unit}`:''}`:'Unavailable')}${pnlCell(p.unrealised_pnl,p.currency||a.account_currency)}${tableCell('Not reported')}${tableCell('Not reported')}${tableCell(p.status||'Unknown')}</tr>`).join('')}</tbody></table>`:
    standard?.positions?.state==='AVAILABLE'?'<p>No open positions (complete broker observation).</p>':`<p class="unavailable">Open positions ${esc(standard?.positions?.reason||'not collected')}.</p>`;
  const orderRows=(standard?.working_orders?.rows)||[];
  const working=orderRows.length?`${standard.working_orders.state!=='AVAILABLE'||standard.working_orders.freshness==='STALE'?'<p class="unavailable">Last-known working orders; current order collection is incomplete or stale.</p>':''}<ul>${orderRows.map(o=>`<li>${esc(o.instrument_id||o.instrument_name||'Instrument unavailable')} · ${esc(o.order_type||'Order')} · ${esc(o.direction||'Direction unavailable')} · qty ${esc(o.quantity==null?'Unavailable':o.quantity)} · ${esc(o.status||'Status unavailable')} · trigger ${esc(portfolioField(o.trigger_price,a.account_currency))} · limit ${esc(portfolioField(o.limit_price,a.account_currency))}</li>`).join('')}</ul>`:standard?.working_orders?.state==='AVAILABLE'?'<p>No working orders (complete broker observation).</p>':`<p class="unavailable">Working orders ${esc(standard?.working_orders?.reason||'not collected')}.</p>`;
  const metricFields=[
    ['Total portfolio value',a?.total_portfolio_value],['Account balance',a?.balance],
    ['Account equity',a?.account_equity],['Cash balance',a?.cash_balance],
    ['Available funds',a?.available_funds],['Buying power',a?.buying_power],
    ['Margin used',a?.margin_used],['Available margin',a?.available_margin],
    ['Initial margin requirement',a?.initial_margin_requirement],
    ['Unrealised P&amp;L',a?.unrealised_pnl],['Realised P&amp;L',a?.realised_pnl],
    ['Daily P&amp;L',a?.daily_pnl],['Total P&amp;L',a?.total_pnl]
  ];
  const details=a?`<h3>${esc(a.broker)} ${esc(a.environment)} · ${esc(a.account_name || a.account_type || 'Account')} · …${esc(a.account_id.slice(-3))}</h3>${isStandardBank?`<div class="portfolio-metrics">${metricFields.map(([label,value])=>`<div><span>${label}</span><h2 style="color:${label.includes('P&amp;L')&&Number.isFinite(value)?value<0?'#B3402F':'#1E7B4F':'inherit'}">${esc(metricValue(label,value,a.account_currency))}</h2></div>`).join('')}</div><p>Source: ${esc(standard?.source||a.broker)} · Retrieved ${esc(when(a.retrieved_at))} · ${esc(a.freshness||a.state)}${a.valuation_at?` · Broker valuation ${esc(when(a.valuation_at))}`:''}</p>${standard?.accounts?.state&&standard.accounts.state!=='AVAILABLE'?`<p class="unavailable">Account information ${esc(standard.accounts.state.toLowerCase())}${standard.accounts.reason?`: ${esc(standard.accounts.reason)}`:''}.</p>`:''}${a.reason?`<p class="unavailable">${esc(a.reason)}</p>`:''}<h4>Broker-reported open positions</h4>${actualPositions}<h4>Broker-reported working orders</h4>${working}`:`<div class="portfolio-metrics"><div><span>Broker available funds</span><h2>${esc(cashLabel(a.available_funds,a.account_currency))}</h2></div><div><span>Broker balance (not equity)</span><h2>${esc(cashLabel(a.balance,a.account_currency))}</h2></div><div><span>Indicative rand equivalent</span><h2>${esc(cashLabel(a.cash_zar,'ZAR'))}</h2></div></div><p>Account read: ${esc(when(a.retrieved_at))} · ${esc(a.state)}</p>${a.conversion?`<p class="muted">1 ${esc(a.account_currency)} = ZAR ${esc(num(a.conversion.zar_per_unit))} · ${esc(a.conversion.source)} · ${esc(a.conversion.timestamp_kind)} ${esc(when(a.conversion.as_of))}. Display-only conversion.</p>`:''}${a.reason?`<p class="unavailable">${esc(a.reason)}</p>`:''}`}`:`<h3>${selectedAccount==='standard-bank'?'Standard Bank portfolio unavailable':'IG account unavailable'}</h3><p>No balance is assumed. ${esc(sb?.reason||'No successful broker snapshot is available.')}</p>`;
  $('#connected-detail').innerHTML=details;
  const usable=!!a&&a.environment==='DEMO'&&a.state==='AVAILABLE'&&connected.control_access;
  $('#journal-entry').querySelectorAll('input,select,textarea,button').forEach(x=>x.disabled=!usable);
  $('#journal-status').textContent=!connected.control_access?'Unlock the journal above to record and review trades.':!a?'Select an available demo account.':a.environment!=='DEMO'?'This journal accepts demo trades only.':`Selected: ${a.broker} …${a.account_id.slice(-3)}. Planned risk and net P&L use ${a.account_currency}.`;
}
async function refreshConnected() {
  if(accountsBusy){accountsRefreshPending=true;return;}
  accountsBusy=true;
  try {
    connected=await api('/api/portfolio/accounts');
    const bank=connected.accounts.find(a=>a.broker==='Standard Bank'&&a.environment==='LIVE');
    if(selectedAccount==='standard-bank')selectedAccount=bank?.key||'standard-bank';
    else if(!connected.accounts.some(a=>a.key===selectedAccount))selectedAccount=bank?.key||connected.accounts[0]?.key||'standard-bank';
    renderConnected();await refreshJournal();
  } catch(e){$('#connected-totals').textContent='Connected balances unavailable: '+e.message;}
  finally{
    accountsBusy=false;
    if(accountsRefreshPending){accountsRefreshPending=false;void refreshConnected();}
  }
}
async function refreshJournal() {
  const key=selectedAccount;
  $('#journal-review').textContent='';
  if(!connected?.control_access||!connected.accounts.some(a=>a.key===key))return;
  try {
    const review=await api(`/api/portfolio/accounts/${key}/trades`);
    if(key!==selectedAccount)return;
    const currency=connected.accounts.find(a=>a.key===key).account_currency;
    $('#journal-review').innerHTML=`<h4>Review: ${review.closed_count} closed · ${review.wins} profitable · net ${esc(cashLabel(review.net_pnl,currency))}</h4><p class="muted">${esc(review.scope)}</p>`+review.trades.map(t=>`<article class="journal-trade"><div class="row"><h4>${esc(t.entry.instrument)} · ${esc(t.entry.direction)} · ${esc(t.outcome)}</h4>${!t.closure?`<button data-close-trade="${esc(t.entry.trade_id)}">Record outcome</button>`:''}</div><p>${esc(num(t.entry.quantity))} at ${esc(num(t.entry.entry_price))} · entered ${esc(when(t.entry.opened_at))} · ${esc(sentence(t.entry.idea_source))}</p><p>Initial stop ${esc(t.entry.stop_price ?? 'not recorded')} · target ${esc(t.entry.target_price ?? 'not recorded')} · planned risk ${esc(cashLabel(t.entry.planned_risk,currency))}</p><p>${esc(t.entry.notes || 'No rationale recorded.')}</p>${t.closure?`<p>Exit ${esc(num(t.closure.exit_price))} · ${esc(when(t.closure.closed_at))} · net ${esc(cashLabel(t.closure.net_pnl,currency))} · ${t.r_multiple==null?'R multiple unavailable':esc(num(t.r_multiple))+' R'}</p><p>${esc(t.closure.notes)}</p>`:''}<small>Recorded ${esc(when(t.entry.recorded_at))} · self-reported${t.entry.retrospective?' · retrospective entry':''}</small></article>`).join('');
    review.trades.forEach((trade,i)=>{
      const article=$('#journal-review').querySelectorAll('.journal-trade')[i];
      article.insertAdjacentHTML('beforeend',(trade.assessment || []).map(note=>`<p class="muted">${esc(note)}</p>`).join(''));
    });
    if(review.patterns?.length)$('#journal-review').innerHTML+='<h4>Patterns in your reported outcomes — descriptive only</h4>'+paperTable(['Instrument','Idea source','Closed','Profitable','Net result'],review.patterns.map(p=>[p.instrument,sentence(p.idea_source),p.closed_count,p.wins,cashLabel(p.net_pnl,currency)]));
    if(!review.trades.length)$('#journal-review').innerHTML+=emptyPaper('No recorded trades for this account yet.');
    $('#journal-review').querySelectorAll('[data-close-trade]').forEach(button=>button.onclick=()=>{
      $('#journal-close').reset();$('#journal-close').elements.trade_id.value=button.dataset.closeTrade;
      $('#journal-close').hidden=false;$('#journal-close').scrollIntoView({behavior:'smooth',block:'center'});
    });
  }catch(e){if(key===selectedAccount)$('#journal-status').textContent=e.message;}
}
function journalPayload(form,numeric,time) {
  const body=Object.fromEntries(new FormData(form));
  numeric.forEach(k=>body[k]=body[k]===''?null:Number(body[k]));
  body[time]=new Date(body[time]).toISOString();
  return body;
}
function prefillPaperTrade(detail) {
  if(!detail || !['LONG','SHORT'].includes(detail.direction))return;
  const form=$('#journal-entry');
  form.reset();entryId=crypto.randomUUID();
  form.elements.instrument.value=detail.instrument || '';
  form.elements.direction.value=detail.direction;
  form.elements.idea_source.value='APP_INSPIRED';
  form.elements.notes.value=detail.notes || '';
  $('#journal-status').textContent='Worksheet loaded. After placing the DEMO trade yourself, enter the actual quantity, price, time, stop, target, risk and broker reference before saving.';
  form.scrollIntoView({behavior:'smooth',block:'center'});
}
$('#journal-entry').onsubmit=async e=>{
  e.preventDefault();const button=e.target.querySelector('button[type=submit]');button.disabled=true;
  try{
    const body=journalPayload(e.target,['quantity','entry_price','stop_price','target_price','planned_risk'],'opened_at');body.trade_id=entryId;
    await post(`/api/portfolio/accounts/${selectedAccount}/trades`,body);
    entryId=crypto.randomUUID();e.target.reset();$('#journal-status').textContent='Trade recorded. No order was submitted; broker cash was not changed.';await refreshJournal();
  }catch(error){$('#journal-status').textContent=error.message;}
  finally{button.disabled=false;}
};
$('#journal-close').onsubmit=async e=>{
  e.preventDefault();const button=e.target.querySelector('button[type=submit]');button.disabled=true;
  try{
    const body=journalPayload(e.target,['exit_price','net_pnl'],'closed_at');const id=body.trade_id;delete body.trade_id;
    await post(`/api/portfolio/accounts/${selectedAccount}/trades/${id}/close`,body);
    e.target.hidden=true;$('#journal-status').textContent='Outcome saved for later review. No broker order was submitted.';await refreshJournal();
  }catch(error){$('#journal-status').textContent=error.message;}
  finally{button.disabled=false;}
};
$('#cancel-journal-close').onclick=()=>$('#journal-close').hidden=true;
$('#refresh-connected').onclick=refreshConnected;
window.addEventListener('portfolio-auth-changed',refreshConnected);
window.addEventListener('paper-trade-prefill',event=>prefillPaperTrade(event.detail));
refreshConnected();
setInterval(()=>{if(!document.hidden)refreshConnected();},60000);
