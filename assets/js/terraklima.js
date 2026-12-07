// menu mobile + images absentes masquées
(function () {
  var b = document.querySelector('.menu-toggle');
  if (b) b.addEventListener('click', function () {
    var open = document.body.classList.toggle('nav-open');
    b.setAttribute('aria-expanded', open ? 'true' : 'false');
  });
  function close() { document.body.classList.remove('nav-open'); if (b) b.setAttribute('aria-expanded', 'false'); }
  document.addEventListener('click', function (e) {
    if (document.body.classList.contains('nav-open') && !e.target.closest('.site-header, .menu-toggle')) close();
  });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') close(); });
  document.querySelectorAll('.content img').forEach(function (img) {
    function hide() { var p = img.closest('p'); (p && p.textContent.trim() === '' ? p : img).style.display = 'none'; }
    if (img.complete && img.naturalWidth === 0) hide(); else img.addEventListener('error', hide);
  });
})();
