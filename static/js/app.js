/* shared: count-up numbers + glow on service cards */
(function(){
 document.querySelectorAll('[data-n]').forEach(function(el){var n=+el.dataset.n,t0=null;var f=function(t){t0=t0||t;var p=Math.min((t-t0)/900,1);el.textContent=Math.round(n*(1-Math.pow(1-p,3))).toLocaleString();if(p<1)requestAnimationFrame(f)};requestAnimationFrame(f)});
 document.querySelectorAll('.svcgrid .card').forEach(function(c){c.onmousemove=function(e){var r=c.getBoundingClientRect();c.style.setProperty('--x',e.clientX-r.left+'px');c.style.setProperty('--y',e.clientY-r.top+'px')};c.onkeydown=function(e){if(e.key==='Enter')c.click()};c.onclick=function(){location.href=c.dataset.href}});
})();
