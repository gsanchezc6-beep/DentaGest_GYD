/* Lista con búsqueda: convierte cada <select data-buscable> en un cuadro donde se escribe parte del nombre
   (sin importar tildes ni mayúsculas) y se elige de las coincidencias. El <select> original sigue enviando el valor. */
(function () {
  "use strict";
  var MAX = 50;  // coincidencias visibles a la vez
  var normalizar = function (t) { return t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(); };

  function mejorar(select, n) {
    var envoltura = document.createElement("div"), cuadro = document.createElement("input"), lista = document.createElement("ul");
    var vacia = select.querySelector('option[value=""]');
    var idCuadro = (select.id || "dg-buscable-" + n) + "-buscar", idLista = idCuadro + "-lista";
    var opciones = Array.prototype.filter.call(select.options, function (o) { return o.value; })
      .map(function (o) { return { o: o, clave: normalizar(o.text + " " + (o.dataset.detalle || "") + " " + (o.dataset.detalle || "").replace(/\D/g, "")), reciente: o.dataset.reciente }; });
    var recientes = opciones.filter(function (x) { return x.reciente !== undefined; })
      .sort(function (a, b) { return a.reciente - b.reciente; });
    var tituloRecientes = select.dataset.recientes;  // con lista vacía se ven solo estos, para no cargar la lista
    var activa = -1, visibles = [];

    envoltura.className = "dg-buscador";
    cuadro.type = "text";
    cuadro.id = idCuadro;
    cuadro.className = select.className.replace("form-select", "form-control") + " dg-buscador-cuadro";
    cuadro.autocomplete = "off";
    cuadro.placeholder = select.dataset.placeholder || "Escribe para buscar…";
    cuadro.setAttribute("role", "combobox");
    cuadro.setAttribute("aria-autocomplete", "list");
    cuadro.setAttribute("aria-expanded", "false");
    cuadro.setAttribute("aria-controls", idLista);
    if (select.required) cuadro.required = true;
    lista.id = idLista;
    lista.className = "dg-buscador-lista";
    lista.setAttribute("role", "listbox");
    lista.hidden = true;

    var etiqueta = select.id && document.querySelector('label[for="' + select.id + '"]');
    if (etiqueta) etiqueta.htmlFor = idCuadro;
    else if (select.getAttribute("aria-label")) cuadro.setAttribute("aria-label", select.getAttribute("aria-label"));

    select.parentNode.insertBefore(envoltura, select);
    envoltura.appendChild(cuadro);
    envoltura.appendChild(lista);
    envoltura.appendChild(select);
    select.classList.add("visually-hidden");
    select.tabIndex = -1;
    select.setAttribute("aria-hidden", "true");

    var textoElegido = function () { return select.value ? select.options[select.selectedIndex].text : ""; };
    cuadro.value = textoElegido();

    function cerrar() { lista.hidden = true; cuadro.setAttribute("aria-expanded", "false"); cuadro.removeAttribute("aria-activedescendant"); activa = -1; }

    function marcar(i) {
      var items = lista.querySelectorAll("[role=option]");
      if (!items.length) return;
      activa = (i + items.length) % items.length;
      items.forEach(function (li, j) { li.classList.toggle("activa", j === activa); li.setAttribute("aria-selected", j === activa); });
      cuadro.setAttribute("aria-activedescendant", items[activa].id);
      items[activa].scrollIntoView({ block: "nearest" });
    }

    function mostrar() {
      var palabras = normalizar(cuadro.value.trim()).split(/\s+/).filter(Boolean);
      if (cuadro.value === textoElegido()) palabras = [];  // al volver al cuadro se ve la lista completa
      var soloRecientes = !palabras.length && tituloRecientes && recientes.length;
      visibles = soloRecientes ? recientes
        : opciones.filter(function (x) { return palabras.every(function (p) { return x.clave.indexOf(p) !== -1; }); });
      lista.innerHTML = "";
      if (soloRecientes) lista.insertAdjacentHTML("beforeend", '<li class="dg-buscador-titulo" role="presentation">' + tituloRecientes + "</li>");
      visibles.slice(0, MAX).forEach(function (x, i) {
        var li = document.createElement("li");
        li.id = idLista + "-" + i;
        li.setAttribute("role", "option");
        li.textContent = x.o.text;
        if (x.o.dataset.detalle) {
          var detalle = document.createElement("span");
          detalle.className = "dg-buscador-detalle";
          detalle.textContent = x.o.dataset.detalle;
          li.appendChild(detalle);
        }
        if (x.o.value === select.value) li.classList.add("elegida");
        li.addEventListener("mousedown", function (e) { e.preventDefault(); elegir(x.o); });
        lista.appendChild(li);
      });
      if (!visibles.length) lista.innerHTML = '<li class="dg-buscador-nada">Sin coincidencias</li>';
      else if (soloRecientes) lista.insertAdjacentHTML("beforeend", '<li class="dg-buscador-nada">Escribe para buscar entre los ' + opciones.length + " (nombre o teléfono)</li>");
      else if (visibles.length > MAX) lista.insertAdjacentHTML("beforeend", '<li class="dg-buscador-nada">Hay ' + (visibles.length - MAX) + " más: escribe más letras</li>");
      lista.hidden = false;
      cuadro.setAttribute("aria-expanded", "true");
      activa = -1;
    }

    function elegir(o) {
      select.value = o.value;
      cuadro.value = o.text;
      cerrar();
      select.dispatchEvent(new Event("change", { bubbles: true }));
    }

    cuadro.addEventListener("focus", function () { cuadro.select(); mostrar(); });
    cuadro.addEventListener("click", mostrar);
    cuadro.addEventListener("input", mostrar);
    cuadro.addEventListener("keydown", function (e) {
      if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); if (lista.hidden) mostrar(); marcar(activa + (e.key === "ArrowDown" ? 1 : -1)); }
      else if (e.key === "Enter" && !lista.hidden) { e.preventDefault(); if (activa >= 0) elegir(visibles[activa].o); else if (visibles.length === 1) elegir(visibles[0].o); }
      else if (e.key === "Escape") { cerrar(); cuadro.value = textoElegido(); }
    });
    cuadro.addEventListener("blur", function () {
      cerrar();
      if (!cuadro.value.trim() && vacia) { select.value = ""; select.dispatchEvent(new Event("change", { bubbles: true })); }
      cuadro.value = textoElegido();  // lo escrito sin elegir no cuenta
    });
    if (select.dataset.navegar !== undefined) select.addEventListener("change", function () { if (select.value) location.href = select.value; });
  }

  var n = 0;
  window.dgBuscable = function (select) { mejorar(select, n++); };  // para filas agregadas después (cobros)
  document.querySelectorAll("select[data-buscable]").forEach(window.dgBuscable);
})();