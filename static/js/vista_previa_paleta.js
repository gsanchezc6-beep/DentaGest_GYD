/* Configuración: al elegir una paleta, toda la pantalla toma esos colores al momento.
   Solo cambia la vista en este navegador; se guarda en la base al pulsar «Guardar configuración». */
(function () {
  var grupo = document.querySelector(".dg-paletas");
  if (!grupo) return;
  var aviso = document.getElementById("dg-aviso-vista-previa");
  var guardada = grupo.dataset.guardada;
  var raiz = document.documentElement.style;
  var VARIABLES = {
    "--dg-marino": "marino", "--dg-azul": "azul", "--dg-menta": "menta", "--dg-menta-oscuro": "mentaOscuro",
    "--dg-turquesa": "turquesa", "--dg-menta-claro": "mentaClaro", "--dg-menta-rgb": "mentaRgb", "--dg-azul-rgb": "azulRgb",
    "--bs-primary-rgb": "primarioRgb", "--bs-link-color-rgb": "primarioRgb", "--bs-link-hover-color-rgb": "azulRgb"
  };

  function aplicar(radio) {
    for (var variable in VARIABLES) raiz.setProperty(variable, radio.dataset[VARIABLES[variable]]);
    var tema = document.querySelector('meta[name="theme-color"]');
    if (tema) tema.content = radio.dataset.azul;
    aviso.hidden = radio.value === guardada;
  }

  grupo.addEventListener("change", function (e) {
    if (e.target.name === "paleta") aplicar(e.target);
  });
  document.getElementById("dg-deshacer-paleta").addEventListener("click", function () {
    var actual = grupo.querySelector('input[value="' + guardada + '"]');
    actual.checked = true;
    aplicar(actual);
    actual.focus();
  });
  var marcada = grupo.querySelector("input:checked");  // tras un error al guardar, se mantiene la elegida
  if (marcada && marcada.value !== guardada) aplicar(marcada);
})();