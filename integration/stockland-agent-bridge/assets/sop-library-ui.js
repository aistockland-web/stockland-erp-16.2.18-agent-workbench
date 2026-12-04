function hrlcSopLibrary(d){
 const data=d.sops||{},items=Array.isArray(data.items)?data.items:[];
 const cards=items.map(x=>{
  const words=[x.id,x.title,x.owner,x.summary,x.language].join(' ').toLowerCase();
  return '<article class="sl-sop-row" data-sop-card data-sop-searchable="'+hrlcEsc(words)+'" data-sop-language="'+hrlcEsc(x.language||'am-ET')+'">'
   +'<div class="sl-sop-main"><span class="sl-sop-code">'+hrlcEsc(x.id)+'</span><h4>'+hrlcEsc(x.title)+'</h4><p>'+hrlcEsc(x.summary||'ERP operating procedure')+'</p></div>'
   +'<div class="sl-sop-meta"><span class="sl-pill ok">OWNER APPROVED</span><b>'+hrlcEsc(x.version||'v1.0')+'</b><small>'+hrlcEsc(x.language||'am-ET')+' · '+hrlcEsc(x.owner||'Process owner')+'</small></div>'
   +'<div class="sl-sop-actions"><button type="button" class="sl-btn sl-btn-sm" data-sop-menu-toggle="'+hrlcEsc(x.id)+'" aria-expanded="false">Actions <span aria-hidden="true">▾</span></button>'
   +'<div class="sl-sop-menu" data-sop-menu="'+hrlcEsc(x.id)+'" hidden>'
   +'<button type="button" data-sop-edit="'+hrlcEsc(x.id)+'" data-title="'+hrlcEsc(x.title)+'" '+(x.editable?'':'disabled')+'>Edit document</button>'
   +'<button type="button" data-sop-download="'+hrlcEsc(x.id)+'" '+(x.downloadable?'':'disabled')+'>Download Word (.docx)</button>'
   +'<button type="button" data-sop-history="'+hrlcEsc(x.id)+'">Version history</button>'
   +'<button type="button" data-sop-share="'+hrlcEsc(x.id)+'" data-title="'+hrlcEsc(x.title)+'">Share access link</button>'
   +'</div></div></article>';
 }).join('');
 const body='<div class="sl-sop-intro"><div><span class="sl-eyebrow">CONTROLLED DOCUMENTS</span><b>Owner-approved ERP policies and procedures</b><p>The 24 supplied SOPs are approved for use. Edit in the ERP, publish a new version, and retain the complete revision history. No additional SOP evidence or approval step is required.</p></div><span class="sl-pill ok">24 APPROVED SOPs</span></div>'
  +(data.error?'<div class="sl-notice sl-danger-block">SOP library could not be loaded: '+hrlcEsc(data.error)+'</div>':'')
  +'<div class="sl-sop-toolbar"><label class="sl-hrlc-search"><span class="sl-hrlc-search-icon" aria-hidden="true">⌕</span><input id="hrlcSopSearch" type="search" aria-label="Search ERP SOPs" placeholder="Search by document title, code, owner or content" autocomplete="off"></label>'
  +'<select id="hrlcSopLanguageFilter" aria-label="Filter SOP language"><option value="all">All languages</option><option value="am">Amharic</option><option value="en">English / bilingual</option></select>'
  +'<span id="hrlcSopCount" class="sl-hrlc-module-count">'+items.length+' documents</span></div>'
  +'<div id="hrlcSopGrid" class="sl-sop-list">'+(cards||'<div class="sl-empty">No SOP documents are available to this role.</div>')+'</div>';
 return hrlcSection('ERP Policy & SOP Library','Owner-approved operating procedures with in-ERP editing, Word downloads and permanent version history.',body);
}
async function downloadHRLSop(code,button,versionId){
 if(!/^STK-ERP-SOP-\d{3}$/.test(String(code||'')))throw new Error('Invalid SOP document reference.');
 const base=A.api_v16||(A.api||'').replace(/\/v1$/,'/v16'),suffix=versionId?'?version_id='+encodeURIComponent(versionId):'';
 const url=resolveTrustedApiUrl('/hr/sops/'+encodeURIComponent(code)+'/download'+suffix,base);
 const response=await fetch(url,{method:'GET',headers:{'X-WP-Nonce':A.nonce},credentials:'same-origin',cache:'no-store'});
 if(!response.ok){let payload={};try{payload=await response.json()}catch(_e){}throw new Error(payload.message||payload.code||('Document download failed ('+response.status+').'))}
 const blob=await response.blob();if(!blob||!blob.size)throw new Error('The server returned an empty document.');
 let filename=code+'.docx';const disposition=response.headers.get('Content-Disposition')||'',match=disposition.match(/filename\*?=(?:UTF-8''|")?([^;"]+)/i);
 if(match){try{filename=decodeURIComponent(match[1].trim().replace(/^"|\"$/g,''))}catch(_e){filename=match[1].trim().replace(/^"|\"$/g,'')}}
 const objectUrl=URL.createObjectURL(blob),link=document.createElement('a');link.href=objectUrl;link.download=filename;link.style.display='none';document.body.appendChild(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(objectUrl),1500);
 toast('Word document generated and downloaded by the ERP server.');
}
function documentEditorToolbarHtml(){
 return '<div class="sl-doc-toolbar" role="toolbar" aria-label="Document formatting">'
  +'<button type="button" data-doc-command="bold" title="Bold"><b>B</b></button><button type="button" data-doc-command="italic" title="Italic"><i>I</i></button>'
  +'<button type="button" data-doc-command="h1" title="Heading 1">H1</button><button type="button" data-doc-command="h2" title="Heading 2">H2</button>'
  +'<button type="button" data-doc-command="bullet" title="Bulleted list">• List</button><button type="button" data-doc-command="number" title="Numbered list">1. List</button>'
  +'<button type="button" data-doc-command="table" title="Insert a Word table">Insert table</button>'
  +'<label class="sl-doc-language">Document language <select data-doc-language><option value="am-ET">Amharic</option><option value="en">English</option></select></label>'
  +'</div>';
}
function bindDocumentToolbar(rootNode){
 const rootEl=rootNode||document;
 rootEl.querySelectorAll('[data-doc-command]').forEach(button=>{
  if(button.__docCommandBound)return;button.__docCommandBound=true;
  button.addEventListener('click',()=>{
   const editor=rootEl.querySelector('#slEditText, #slSopEditText');if(!editor)return;
   const command=button.dataset.docCommand,start=editor.selectionStart,end=editor.selectionEnd,value=editor.value,selected=value.slice(start,end)||'Text';
   let before='',after='',replacement=selected;
   if(command==='bold'){before='**';after='**'}
   else if(command==='italic'){before='*';after='*'}
   else if(command==='h1'||command==='h2'){const lineStart=value.lastIndexOf('\n',Math.max(0,start-1))+1;editor.setRangeText((command==='h1'?'# ':'## ')+value.slice(lineStart,end),lineStart,end,'select');editor.dispatchEvent(new Event('input',{bubbles:true}));editor.focus();return}
   else if(command==='bullet'||command==='number'){const lines=selected.split('\n');replacement=lines.map((line,i)=>command==='bullet'?'• '+line:(i+1)+'. '+line).join('\n')}
   else if(command==='table'){replacement='| Column 1 | Column 2 |\n| --- | --- |\n| '+(selected==='Text'?'Value':selected)+' | Description |'}
   editor.setRangeText(before+replacement+after,start,end,'select');editor.dispatchEvent(new Event('input',{bubbles:true}));editor.focus();
  });
 });
 rootEl.querySelectorAll('[data-doc-language]').forEach(select=>{
  if(select.__docLanguageBound)return;select.__docLanguageBound=true;
  select.addEventListener('change',()=>{const editor=rootEl.querySelector('#slEditText, #slSopEditText');if(editor){editor.lang=select.value;editor.dir='auto';editor.focus();}});
 });
}
async function openStocklandSopEditor(code,title){
 let doc;try{doc=await api16('/hr/sops/'+encodeURIComponent(code)+'/content')}catch(e){toast(e.message||'The SOP could not be opened.',true);return}
 if(!doc.editable){toast(doc.note||'This document cannot be edited on this server.',true);return}
 const ov=document.createElement('div');ov.className='sl-overlay sl-sop-editor-overlay';
 ov.innerHTML='<section class="sl-modal sl-accessible-dialog sl-editor sl-sop-editor" role="dialog" aria-modal="true" aria-labelledby="slSopEditTitle">'
  +'<div class="sl-sop-editor-head"><div><span class="sl-eyebrow">OWNER-APPROVED DOCUMENT</span><h2 id="slSopEditTitle">'+hrlcEsc(doc.title||title||code)+'</h2><p>'+hrlcEsc(doc.note||'')+'</p></div><button type="button" class="sl-icon-btn" id="slSopEditClose" aria-label="Close document editor">×</button></div>'
  +'<div class="sl-sop-editor-fields"><label>Document title<input id="slSopEditTitleInput" maxlength="190" value="'+hrlcEsc(doc.title||title||code)+'"></label><label>New version<input id="slSopVersion" maxlength="40" value="'+hrlcEsc(nextVersionLabel(doc.version_label))+'"></label></div>'
  +documentEditorToolbarHtml()
  +'<div class="sl-sop-editor-canvas"><textarea id="slSopEditText" rows="22" dir="auto" lang="am-ET" spellcheck="true" aria-label="Amharic and English SOP document content"></textarea><div class="sl-sop-editor-footer"><span id="slSopEditCount" aria-live="polite"></span><span>Amharic (Geez) and English · Word DOCX output</span></div></div>'
  +'<div class="sl-action-row"><button type="button" class="sl-btn" id="slSopEditDownload">Download current</button><button type="button" class="sl-btn" id="slSopEditHistory">Version history</button><button type="button" class="sl-btn" id="slSopEditCancel">Cancel</button><button type="button" class="sl-btn primary" id="slSopEditSave">Publish approved revision</button></div>'
  +'<p class="sl-sop-publish-note">Publishing updates the current approved version immediately. The previous version is preserved; no second SOP approval is requested.</p></section>';
 document.body.appendChild(ov);const g=id=>ov.querySelector('#'+id),ta=g('slSopEditText');ta.value=doc.text||'';
 const count=()=>{g('slSopEditCount').textContent=ta.value.length.toLocaleString()+' / 200,000 characters';};count();ta.addEventListener('input',count);bindDocumentToolbar(ov);
 const close=()=>{document.removeEventListener('keydown',onKey);ov.remove()},onKey=e=>{if(e.key==='Escape')close()};document.addEventListener('keydown',onKey);
 g('slSopEditClose').onclick=close;g('slSopEditCancel').onclick=close;g('slSopEditDownload').onclick=()=>downloadHRLSop(code);
 g('slSopEditHistory').onclick=()=>openStocklandSopHistory(code,doc.title||title||code);
 g('slSopEditSave').onclick=async()=>{const button=g('slSopEditSave');button.disabled=true;try{const result=await api16('/hr/sops/'+encodeURIComponent(code)+'/revise',{method:'POST',body:JSON.stringify({title:g('slSopEditTitleInput').value.trim(),version_label:g('slSopVersion').value.trim(),content:ta.value})});toast('Published approved SOP version '+result.version_label+'. Previous versions remain in history.');close();state.hrLifecycleLoaded=false;await loadHRLifecycle()}catch(e){toast(e.message||'The SOP revision could not be published.',true);button.disabled=false}};
 requestAnimationFrame(()=>ta.focus());
}
async function openStocklandSopHistory(code,title){
 let result;try{result=await api16('/hr/sops/'+encodeURIComponent(code)+'/history')}catch(e){toast(e.message||'Version history could not be loaded.',true);return}
 const items=Array.isArray(result.items)?result.items:[],ov=document.createElement('div');ov.className='sl-overlay';
 const rows=items.map(x=>'<tr><td><b>'+hrlcEsc(x.version)+'</b></td><td>'+hrlcStatus(x.status)+'</td><td>'+hrlcEsc(x.created_by||'')+'</td><td>'+hrlcEsc(x.created_at||'')+'</td><td><span class="sl-mini">'+hrlcEsc(String(x.sha256||'').slice(0,12))+'</span></td><td><button type="button" class="sl-btn sl-btn-sm" data-history-download="'+Number(x.id)+'">Download</button></td></tr>').join('');
 ov.innerHTML='<section class="sl-modal sl-accessible-dialog sl-sop-history" role="dialog" aria-modal="true" aria-labelledby="slSopHistoryTitle"><div class="sl-page-title"><div><span class="sl-eyebrow">CONTROLLED REVISION HISTORY</span><h2 id="slSopHistoryTitle">'+hrlcEsc(title||code)+'</h2><p class="sl-sub">'+hrlcEsc(code)+' · '+items.length+' retained version(s)</p></div><button class="sl-icon-btn" id="slSopHistoryClose" aria-label="Close">×</button></div><div class="sl-table-wrap"><table class="sl-table"><thead><tr><th>Version</th><th>Status</th><th>Changed by</th><th>Date</th><th>SHA-256</th><th>File</th></tr></thead><tbody>'+rows+'</tbody></table></div><div class="sl-action-row"><button type="button" class="sl-btn" id="slSopHistoryDone">Done</button></div></section>';
 document.body.appendChild(ov);const close=()=>ov.remove();ov.querySelector('#slSopHistoryClose').onclick=close;ov.querySelector('#slSopHistoryDone').onclick=close;ov.onclick=e=>{if(e.target===ov)close()};
 ov.querySelectorAll('[data-history-download]').forEach(b=>b.addEventListener('click',async()=>{b.disabled=true;try{await downloadHRLSop(code,b,Number(b.dataset.historyDownload))}catch(e){toast(e.message||'Download failed.',true)}finally{b.disabled=false}}));
}
function openStocklandSopShare(code,title){
 const url=location.origin+location.pathname;
 slShareDialog({title:'Share SOP access link',note:'This shares a link to the ERP, not the document file. Recipients must sign in and have HR document access.',url,subject:BR().product+' SOP: '+title,text:'Please open the Owner-approved ERP procedure "'+title+'" ('+code+') in the ERP → HR & Payroll → ERP Policy & SOP Library. Sign-in and assigned ERP permission are required.'});
}
function bindSopLibrary(){
 const search=document.getElementById('hrlcSopSearch'),language=document.getElementById('hrlcSopLanguageFilter'),count=document.getElementById('hrlcSopCount');
 const apply=()=>{const q=String(search?.value||'').trim().toLowerCase(),lang=String(language?.value||'all');let visible=0;
  document.querySelectorAll('[data-sop-card]').forEach(card=>{const langCode=String(card.dataset.sopLanguage||'').toLowerCase(),langMatch=lang==='all'||(lang==='am'?langCode.startsWith('am'):!langCode.startsWith('am')),show=langMatch&&(!q||String(card.dataset.sopSearchable||'').includes(q));card.hidden=!show;if(show)visible++});
  if(count)count.textContent=(q||lang!=='all'?visible+' matching documents':visible+' approved documents');
 };
 if(search&&!search.__sopBound){search.__sopBound=true;search.addEventListener('input',apply);apply();}
 if(language&&!language.__sopBound){language.__sopBound=true;language.addEventListener('change',apply);apply();}
 document.querySelectorAll('[data-sop-menu-toggle]').forEach(button=>{if(button.__sopMenuBound)return;button.__sopMenuBound=true;button.addEventListener('click',()=>{const code=button.dataset.sopMenuToggle,menu=document.querySelector('[data-sop-menu="'+code+'"]'),opening=menu?.hidden;document.querySelectorAll('[data-sop-menu]').forEach(x=>x.hidden=true);document.querySelectorAll('[data-sop-menu-toggle]').forEach(x=>x.setAttribute('aria-expanded','false'));if(menu){menu.hidden=!opening;button.setAttribute('aria-expanded',String(!!opening));}})});
 document.querySelectorAll('[data-sop-edit]').forEach(button=>{if(button.__sopActionBound)return;button.__sopActionBound=true;button.addEventListener('click',()=>{openStocklandSopEditor(button.dataset.sopEdit,button.dataset.title);const menu=button.closest('[data-sop-menu]');if(menu)menu.hidden=true;});});
 document.querySelectorAll('[data-sop-download]').forEach(button=>{if(button.__sopActionBound)return;button.__sopActionBound=true;button.addEventListener('click',async()=>{button.disabled=true;try{await downloadHRLSop(button.dataset.sopDownload,button)}catch(e){toast(e.message||'Document download failed.',true)}finally{button.disabled=false;const menu=button.closest('[data-sop-menu]');if(menu)menu.hidden=true;}})});
 document.querySelectorAll('[data-sop-history]').forEach(button=>{if(button.__sopActionBound)return;button.__sopActionBound=true;button.addEventListener('click',()=>{openStocklandSopHistory(button.dataset.sopHistory,button.closest('[data-sop-card]')?.querySelector('h4')?.textContent||button.dataset.sopHistory);const menu=button.closest('[data-sop-menu]');if(menu)menu.hidden=true;});});
 document.querySelectorAll('[data-sop-share]').forEach(button=>{if(button.__sopActionBound)return;button.__sopActionBound=true;button.addEventListener('click',()=>{openStocklandSopShare(button.dataset.sopShare,button.dataset.title);const menu=button.closest('[data-sop-menu]');if(menu)menu.hidden=true;});});
}
