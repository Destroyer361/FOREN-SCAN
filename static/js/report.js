/* Report page behaviour: filter tabs + detail side panel (works for reports inserted later by scanner.js) */
(function(){
 var ov=document.getElementById('ovl'),dp=document.getElementById('drw');if(!ov)return;
 function close(){ov.classList.remove('on')}
 document.addEventListener('click',function(e){
  var tab=e.target.closest('.rtabs button');
  if(tab){var rep=tab.closest('.rep');[].forEach.call(tab.parentNode.children,function(b){b.classList.toggle('on',b===tab)});
   [].forEach.call(rep.querySelectorAll('.tile'),function(t){t.hidden=!(tab.dataset.k==='all'||t.dataset.g===tab.dataset.k)});return}
  var t=e.target.closest('.tile');
  if(t){dp.className='drw '+t.dataset.g;dp.innerHTML='<button class="dx" aria-label="Close">✕</button>'+t.querySelector('.dtl').innerHTML;ov.classList.add('on');return}
  if(e.target.closest('.dx')||e.target===ov)close();
 });
 document.addEventListener('keydown',function(e){if(e.key==='Escape')close();if(e.key==='Enter'&&e.target.classList&&e.target.classList.contains('tile'))e.target.click()});
})();
