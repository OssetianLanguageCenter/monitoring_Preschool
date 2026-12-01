(function () {
  var nodes = document.querySelectorAll("[data-poll]");
  if (!nodes.length) {
    return;
  }

  nodes.forEach(function (node) {
    var url = node.getAttribute("data-poll");
    var interval = parseInt(node.getAttribute("data-poll-interval"), 10) || 15000;

    setInterval(function () {
      fetch(url, { headers: { "X-Requested-With": "poll" } })
        .then(function (response) {
          return response.ok ? response.text() : null;
        })
        .then(function (html) {
          if (html !== null) {
            node.innerHTML = html;
          }
        })
        .catch(function () {
          /* нет сети — попробуем в следующий раз */
        });
    }, interval);
  });
})();
