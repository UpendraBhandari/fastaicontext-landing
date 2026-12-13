/* Runs on every page (loaded with defer from partials/head.html).
   - Theme switch: stored in localStorage "fac-theme"; without a stored choice the page
     default (data-default-theme on <html>) applies, else the device setting.
     The first paint is set by the small inline script in partials/head.html; keep the two in step.
   - Pauses the animations of any section that is off screen (adds .off, see base.css). */
(function(){
var d=document.documentElement,b=document.getElementById("theme-toggle"),mq=window.matchMedia?matchMedia("(prefers-color-scheme: light)"):null;
function stored(){try{var t=localStorage.getItem("fac-theme");return t==="light"||t==="dark"?t:null}catch(e){return null}}
function fallback(){var s=d.getAttribute("data-default-theme");return s==="light"||s==="dark"?s:(mq&&mq.matches?"light":"dark")}
var tc=document.querySelector('meta[name="theme-color"]');
function apply(t){d.setAttribute("data-theme",t);if(tc)tc.setAttribute("content",t==="dark"?"#0c0e17":"#f6f7fb");if(b){var l=t==="dark"?"Switch to the light theme":"Switch to the dark theme";b.setAttribute("aria-label",l);b.setAttribute("title",l)}}
apply(stored()||fallback());
if(b){b.hidden=false;b.addEventListener("click",function(){var t=d.getAttribute("data-theme")==="dark"?"light":"dark";try{localStorage.setItem("fac-theme",t)}catch(e){}apply(t)})}
if(mq){var f=function(){if(!stored())apply(fallback())};if(mq.addEventListener)mq.addEventListener("change",f);else if(mq.addListener)mq.addListener(f)}
if("IntersectionObserver" in window){var io=new IntersectionObserver(function(es){es.forEach(function(e){e.target.classList.toggle("off",!e.isIntersecting)})},{rootMargin:"160px 0px"});
[].forEach.call(document.querySelectorAll("main>section"),function(s){io.observe(s)})}
})();
