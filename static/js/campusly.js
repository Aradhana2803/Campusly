(function () {
  var root = document.documentElement;

  var toggle = document.querySelector('[data-theme-toggle]');
  if (toggle) {
    toggle.addEventListener('click', function () {
      var next = root.dataset.theme === 'dark' ? 'light' : 'dark';
      root.dataset.theme = next;
      try { localStorage.setItem('campusly-theme', next); } catch (e) {}
    });
  }

  document.addEventListener('click', function (e) {
    document.querySelectorAll('details.menu[open]').forEach(function (menu) {
      if (!menu.contains(e.target)) menu.open = false;
    });
  });

  var track = document.querySelector('.track');
  if (track && track.children.length > 1) {
    var count = document.querySelector('.count');
    document.querySelectorAll('.g-nav').forEach(function (btn) {
      btn.addEventListener('click', function () {
        track.scrollBy({ left: track.clientWidth * Number(btn.dataset.dir), behavior: 'smooth' });
      });
    });
    track.addEventListener('scroll', function () {
      var i = Math.round(track.scrollLeft / track.clientWidth) + 1;
      count.textContent = i + '/' + track.children.length;
    }, { passive: true });
  }

  // Listing form: show only the fields that fit the chosen category.
  var category = document.querySelector('#id_category');
  var conditional = document.querySelectorAll('[data-for]');
  if (category && conditional.length) {
    var update = function () {
      conditional.forEach(function (el) {
        el.hidden = el.dataset.for.split(' ').indexOf(category.value) === -1;
      });
    };
    category.addEventListener('change', update);
    update();
  }

  var chat = document.querySelector('.chat');
  if (chat) chat.scrollTop = chat.scrollHeight;
})();
