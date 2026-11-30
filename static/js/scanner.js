/* Scanner page: upload → remove → scan line → real API report.
   Nothing selected = run ALL checks. Some selected = only those. */
(function(){
 var root=document.getElementById('scanner');if(!root)return;
 var $=function(q){return root.querySelector(q)},A=function(q){return[].slice.call(root.querySelectorAll(q))};
 function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
 var inp=$('input[type=file]'),dz=$('.dz'),pv=$('.pv'),img=$('.pv img'),an=$('.an'),mt=$('.mt'),rm=$('.rm'),rs=$('.rs'),pb=$('.prog b'),intro=rs.innerHTML,file=null,busy=false,done=false;
 function label(){if(busy)return;var n=A('.ch.on').length,t=A('.ch').length;an.textContent=(done?'Analyze Again':'Analyze Image')+' — '+(n?n+' selected':'all '+t+' checks')}
 function reset(){if(busy)return;file=null;done=false;inp.value='';pv.hidden=true;dz.hidden=false;rm.hidden=true;mt.textContent='';an.disabled=true;pb.style.width='0';rs.innerHTML=intro;label()}
 function setFile(f){if(!f||f.type.indexOf('image')!==0||busy)return;file=f;done=false;img.src=URL.createObjectURL(f);pv.hidden=false;dz.hidden=true;rm.hidden=false;mt.textContent=f.name+' · '+(f.size/1024).toFixed(1)+' KB';an.disabled=false;pb.style.width='0';rs.innerHTML='<div class="box"><p class="empty">Image ready. Choose what to check (or leave all unselected to run everything), then press <b>Analyze</b>.</p></div>';label()}
 inp.onchange=function(){setFile(inp.files[0])};
 dz.addEventListener('keydown',function(e){if(e.key==='Enter')inp.click()});
 ['dragover','dragenter'].forEach(function(ev){dz.addEventListener(ev,function(e){e.preventDefault();dz.classList.add('drag')})});
 ['dragleave','drop'].forEach(function(ev){dz.addEventListener(ev,function(){dz.classList.remove('drag')})});
 dz.addEventListener('drop',function(e){e.preventDefault();setFile(e.dataTransfer.files[0])});
 $('.x').onclick=reset;rm.onclick=reset;
 A('.ch').forEach(function(c){c.onclick=function(){c.classList.toggle('on');label()}});
 $('.all').onclick=function(){A('.ch').forEach(function(c){c.classList.add('on')});label()};
 $('.none').onclick=function(){A('.ch').forEach(function(c){c.classList.remove('on')});label()};
 an.onclick=function(){
  if(!file||busy)return;var sel=A('.ch.on');if(!sel.length)sel=A('.ch');
  busy=true;an.disabled=true;an.textContent='Scanning…';pv.classList.add('scan');pb.style.width='5%';rs.innerHTML='<div class="box"><div class="scn"></div></div>';
  var box=$('.scn'),i=0,p=5,t0=Date.now();
  var iv=setInterval(function(){var l=box.lastChild;if(l){l.className='d';l.textContent='✓ '+l.dataset.n}
   var d=document.createElement('div');d.dataset.n=sel[i%sel.length].textContent;d.textContent='› Checking '+d.dataset.n+'…';box.appendChild(d);if(box.children.length>7)box.removeChild(box.firstChild);i++;p+=(90-p)*.12;pb.style.width=p+'%'},420);
  var fd=new FormData();fd.append('image',file);sel.forEach(function(c){fd.append('features',c.dataset.key)});
  var lid=$('.lid');if(lid)fd.append('list_id',lid.value.trim());
  fetch(root.dataset.api,{method:'POST',body:fd,credentials:'same-origin'}).then(function(r){if(r.status===401){location.href=root.dataset.login;throw 0}return r.json().catch(function(){return{ok:false,error:'Server error (HTTP '+r.status+')'}})}).then(function(j){
   setTimeout(function(){clearInterval(iv);pb.style.width='100%';pv.classList.remove('scan');busy=false;an.disabled=false;done=true;label();
    rs.innerHTML=j.ok?'<div class="ract noprint"><a class="rbtn" href="'+root.dataset.history+'/'+j.scan_id+'">📂 Open in History</a><a class="rbtn" href="#" onclick="window.print();return false">🖨 Print</a><a class="rbtn pri" href="'+root.dataset.exports+'/new/'+j.scan_id+'">⬇ Export PDF</a></div>'+j.html:'<div class="box"><div class="ov err"><b>Scan failed</b>'+esc(j.error||'Something went wrong.')+'</div></div>'},Math.max(0,1800-(Date.now()-t0)))
  }).catch(function(e){if(e===0)return;clearInterval(iv);pv.classList.remove('scan');busy=false;an.disabled=false;pb.style.width='0';label();rs.innerHTML='<div class="box"><div class="ov err"><b>Scan failed</b>Could not reach the server.</div></div>'})
 };
 label();
})();
