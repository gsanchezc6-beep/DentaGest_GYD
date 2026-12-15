/* DentaGest · Revisión V3 · MP-08, MP-12 a MP-17 · 22/11/2026
   Plugin local para Figma Design. Todo es ficticio y editable.
   La simulación usa estados navegables: Figma NO ejecuta una base de datos,
   ni acepta mecanografía real de los campos de este prototipo estático. */
(async () => {
'use strict';
const C={navy:'#132C3F',text:'#1C3445',muted:'#718697',bg:'#F4F8FB',white:'#FFFFFF',line:'#E1E9EE',teal:'#13858A',deep:'#0D666F',pale:'#E7F7F5',green:'#278469',greenbg:'#E5F6EA',red:'#C44451',redbg:'#FFF0F0',orange:'#B06B18',orangebg:'#FFF4DF',sky:'#E8F0FA',gray:'#EEF0F2'};
const W=1440,H=900,SIDE=232, PAGES={}, LINKS=[];let seq=0;
const fonts={Regular:{family:'Inter',style:'Regular'},Medium:{family:'Inter',style:'Medium'},Bold:{family:'Inter',style:'Bold'}};
for(const k of Object.keys(fonts)){
  try{
    await figma.loadFontAsync(fonts[k]);
  }catch(e){
    console.warn('No se pudo cargar Inter '+k+'; se usa Regular.',e);
    fonts[k]=fonts.Regular;
    await figma.loadFontAsync(fonts.Regular);
  }
}
function rgb(hex){hex=hex.replace('#','');return {r:parseInt(hex.slice(0,2),16)/255,g:parseInt(hex.slice(2,4),16)/255,b:parseInt(hex.slice(4,6),16)/255};}
const paint=hex=>[{type:'SOLID',color:rgb(hex)}];
function rect(p,n,x,y,w,h,bg,rad=0,border=null){let z=figma.createRectangle();z.name=n;z.resize(w,h);p.appendChild(z);z.x=x;z.y=y;z.fills=bg?paint(bg):[];z.cornerRadius=rad;if(border){z.strokes=paint(border);z.strokeWeight=1;}return z;}
function frame(p,n,x,y,w,h,bg,rad=0,border=null){let z=figma.createFrame();z.name=n;z.resize(w,h);p.appendChild(z);z.x=x;z.y=y;z.fills=bg?paint(bg):[];z.cornerRadius=rad;z.clipsContent=false;if(border){z.strokes=paint(border);z.strokeWeight=1;}return z;}
function text(p,n,s,x,y,w=300,size=15,col=C.text,bold=false,align='LEFT'){
let z=figma.createText();z.name=n;p.appendChild(z);z.fontName=fonts[bold?'Bold':'Regular'];z.fontSize=size;z.fills=paint(col);z.characters=String(s);z.textAutoResize='HEIGHT';z.resize(w,Math.max(20,size*1.5));z.x=x;z.y=y;z.textAlignHorizontal=align;return z;
}
function bind(node,key){if(key)LINKS.push({node,key});return node;}
function button(p,label,x,y,w=160,h=44,style='primary',target=null,sz=14){const palette={primary:[C.teal,C.white],secondary:[C.white,C.teal],soft:[C.pale,C.teal],danger:[C.redbg,C.red],ghost:[C.white,C.muted]};let [bg,fg]=palette[style]||palette.primary;let f=frame(p,'Botón · '+label,x,y,w,h,bg,10,style==='secondary'?C.line:null);text(f,'Texto · '+label,label,7,Math.max(7,(h-sz*1.5)/2),w-14,sz,fg,true,'CENTER');bind(f,target);return f;}
function pill(p,s,x,y,w=118,style='green'){const colors={green:[C.greenbg,C.green],orange:[C.orangebg,C.orange],red:[C.redbg,C.red],teal:[C.pale,C.teal],gray:[C.sky,C.muted]};let [bg,fg]=colors[style];rect(p,'Estado '+s,x,y,w,28,bg,15);text(p,'Etiqueta estado',s,x+6,y+5,w-12,11,fg,true,'CENTER');}
function panel(p,title,x,y,w,h){rect(p,'Tarjeta · '+title,x,y,w,h,C.white,16,C.line);if(title)text(p,'Título tarjeta',title,x+24,y+22,w-48,18,C.navy,true);}
function field(p,label,value,x,y,w=310,{invalid=false,help='',to=null,placeholder=false,dropdown=false}={}){
text(p,'Etiqueta campo · '+label,label,x,y,w,13,C.text,true);
let box=frame(p,'Campo editable · '+label,x,y+25,w,47,invalid?C.redbg:C.white,9,invalid?C.red:C.line);
text(box,'Contenido · '+label,value||'Seleccionar...',14,13,w-28,14,(placeholder||!value)?C.muted:C.text);
if(dropdown)text(box,'Desplegable','⌄',w-36,13,25,17,C.muted,true,'CENTER');
if(to)bind(box,to);
if(help)text(p,'Mensaje campo',help,x,y+79,w,12,invalid?C.red:C.muted);
return box;
}
function rule(p,x,y,w){rect(p,'Separador',x,y,w,1,C.line);}
function cell(p,s,x,y,w,style='plain'){if(style!=='plain')pill(p,s,x,y+2,w-8,style);else text(p,'Valor de tabla',s,x+2,y+8,w-6,13,C.text);}
function message(p,s,x,y,w,kind='error'){const fail=kind==='error';rect(p,'Mensaje',x,y,w,54,fail?C.redbg:C.pale,9);text(p,'Mensaje',s,x+15,y+17,w-30,13,fail?C.red:C.deep,true);}
const NAV=[['Inicio','P02'],['Agenda','P03'],['Pacientes','P05'],['Cobros','P07'],['Reportes','P08'],['Servicios','P09']];
const page=figma.createPage();page.name='DentaGest V3 · Correcciones MP · David Vaca';await figma.setCurrentPageAsync(page);
function screen(key,title,nav='P02',subtitle=''){
const ix=seq++;let p=figma.createFrame();p.name=key+' · '+title;p.resize(W,H);page.appendChild(p);p.x=(ix%4)*1540;p.y=Math.floor(ix/4)*1010;p.fills=paint(C.bg);p.clipsContent=true;PAGES[key]=p;
rect(p,'Barra lateral',0,0,SIDE,H,C.white);rect(p,'Logo',27,28,40,40,C.teal,12);text(p,'Inicial marca','D',38,35,20,22,C.white,true,'CENTER');text(p,'Nombre marca','DentaGest',78,34,150,23,C.navy,true);text(p,'Tipo de servicio','CONSULTORIO DENTAL',27,98,186,11,C.muted,true);
NAV.forEach((item,i)=>{let y=132+61*i;let n=frame(p,'Navegación · '+item[0],17,y,198,45,item[1]===nav?C.pale:C.white,9);rect(n,'Indicador',13,13,7,18,item[1]===nav?C.teal:'#C9D6DD',3);text(n,'Nombre sección',item[0],34,13,155,14,item[1]===nav?C.teal:C.muted,item[1]===nav);bind(n,item[1]);});
rule(p,24,817,182);text(p,'Perfil','Dra. Sofía Vega',27,835,185,13,C.text,true);text(p,'Consultorio','Consultorio odontológico',27,857,186,11,C.muted);
rect(p,'Barra superior',SIDE,0,W-SIDE,75,C.white);rule(p,SIDE,75,W-SIDE);text(p,'Título pantalla',title,271,103,900,29,C.navy,true);if(subtitle)text(p,'Descripción de sección',subtitle,272,145,975,14,C.muted);text(p,'Fecha','Lun 23 de noviembre de 2026',1133,28,273,13,C.muted,false,'RIGHT');return p;
}
function login(key='P01',mode='ok'){
const ix=seq++;let p=figma.createFrame();p.name=key+' · Inicio de sesión';p.resize(W,H);page.appendChild(p);p.x=(ix%4)*1540;p.y=Math.floor(ix/4)*1010;p.fills=paint('#EAF6F4');PAGES[key]=p;
rect(p,'Panel de bienvenida',0,0,610,H,C.navy);rect(p,'Marca',80,128,69,69,C.teal,17);text(p,'Letra D','D',102,144,31,39,C.white,true,'CENTER');text(p,'DentaGest','DentaGest',80,248,460,43,C.white,true);text(p,'Descripción','Tu consulta, organizada.\nCitas, pacientes y cobros en un solo lugar.',80,326,475,22,'#C5DEDD');
panel(p,'',754,169,520,545);text(p,'Título',mode==='error'?'Verifica tus credenciales':'Bienvenida de nuevo',806,226,425,29,C.navy,true);text(p,'Descripción','Inicia sesión para gestionar el consultorio.',807,272,425,15,C.muted);
if(mode==='error')message(p,'Usuario o contraseña incorrectos.',811,312,410,'error');
field(p,'Usuario','odontologa.demo',811,mode==='error'?402:350,411);field(p,'Contraseña',mode==='bad'?'••••':'••••••••',811,mode==='error'?504:457,411,{to:mode==='error'?'P01':'LOGIN_BAD'});
button(p,'Iniciar sesión',811,mode==='error'?646:570,411,52,'primary',mode==='bad'?'LOGIN_ERROR':'P02',16);
text(p,'Aviso','Acceso exclusivo del consultorio',817,753,410,13,C.muted);return p;
}
login();login('LOGIN_BAD','bad');login('LOGIN_ERROR','error');
const MON_APPOINTMENTS=[
  {t:'09:00',person:'Eduardo Ruiz',service:'Control general',state:'Atendida',paid:true,price:20},
  {t:'10:30',person:'Rosa Castillo',service:'Resina simple',state:'Atendida',paid:true,price:50},
  {t:'12:30',person:'Diego Ortiz',service:'Extracción simple',state:'Atendida',paid:true,price:65},
  {t:'15:00',person:'Ana Morales',service:'Limpieza dental',state:'Programada',paid:false,price:35},
  {t:'16:00',person:'Luis Gómez',service:'Control general',state:'Programada',paid:false,price:20},
  {t:'17:30',person:'Carla Torres',service:'Control general',state:'Programada',paid:false,price:20}
];
const TUE_APPOINTMENTS=[{t:'10:00',person:'María Pérez',service:'Limpieza dental'},{t:'12:30',person:'Pablo Solís',service:'Control general'}];
function home(key='P02',maria=false,pablo=false,anaPaid=false){
 let p=screen(key,'Panel principal','P02','Agenda y recordatorios del consultorio');
 panel(p,'Citas de hoy',272,193,349,129);text(p,'Cantidad','6 citas',299,242,252,35,C.navy,true);
 panel(p,'Cobros registrados hoy',639,193,349,129);text(p,'Monto',anaPaid?'$170.00':'$135.00',665,242,259,34,C.navy,true);
 panel(p,'Recordatorios para mañana',1006,193,396,129);text(p,'Cantidad','2 pacientes',1030,243,295,30,C.navy,true);
 panel(p,'Atenciones de hoy · lunes 23',272,344,714,493);
 const x=[294,357,485,621,724,843];const ws=[58,124,132,102,106,124];
 ['HORA','PACIENTE','SERVICIO','ESTADO','PAGO','ACCIÓN'].forEach((h,i)=>text(p,'Columna '+h,h,x[i],403,ws[i],11,C.muted,true));rule(p,292,426,673);
 MON_APPOINTMENTS.forEach((r,i)=>{let y=441+i*55;cell(p,r.t,x[0],y,57);cell(p,r.person,x[1],y,124);cell(p,r.service,x[2],y,132);cell(p,r.state,x[3],y,99);let paid=r.paid||(anaPaid&&r.person==='Ana Morales');pill(p,paid?'Pagado':'Pendiente',x[4],y+2,95,paid?'green':'orange');let t=r.person==='Ana Morales'?(anaPaid?'P07_ALREADY_PAID':'P07'):r.person==='Carla Torres'?'P07_CARLA':paid?'P07_ALREADY_PAID':'P07';button(p,paid?'Ver pago':'Cobrar',x[5],y,115,36,paid?'secondary':'primary',t,12);rule(p,295,y+46,668);});
 button(p,'Ver agenda',297,787,170,39,'secondary','P03');
 panel(p,'Mañana · martes 24',1001,344,401,493);
 const reminderRows=[{name:'María Pérez',hour:'10:00',service:'Limpieza dental',sent:maria,at:403,key:'MARIA',history:'P05_MARIA'},{name:'Pablo Solís',hour:'12:30',service:'Control general',sent:pablo,at:596,key:'PABLO',history:'P05_PABLO'}];
 reminderRows.forEach(r=>{text(p,'Paciente',r.name+' · '+r.hour,1024,r.at,242,15,C.navy,true);pill(p,r.sent?'Enviado':'Pendiente',1285,r.at-5,97,r.sent?'green':'orange');text(p,'Servicio',r.service,1024,r.at+33,245,13,C.muted);let otherSent=r.key==='MARIA'?pablo:maria;let reminderTarget='REMINDER_'+r.key+(r.sent?(otherSent?'_BOTH_SENT':'_SENT'):(otherSent?'_AFTER_'+(r.key==='MARIA'?'PABLO':'MARIA'):''));button(p,r.sent?'Ver mensaje':'WhatsApp',1024,r.at+60,172,41,'soft',reminderTarget);button(p,'Ver historial',1208,r.at+60,166,41,'secondary',r.history);});
 rule(p,1024,566,350);button(p,'Nueva cita',1209,104,192,45,'primary','P04');return p;
}
home();home('P02_MARIA_SENT',true,false);home('P02_PABLO_SENT',false,true);home('P02_BOTH_SENT',true,true);home('P02_ANA_PAID',false,false,true);
function reminder(key,who,sent=false,otherSent=false){let name=who==='MARIA'?'María Pérez':'Pablo Solís';let t=who==='MARIA'?'10:00':'12:30';let p=screen(key,'Recordatorio de cita','P02','Confirme el envío del recordatorio');panel(p,'Recordatorio por WhatsApp',323,218,1009,468);pill(p,sent?'Enviado':'Pendiente',356,261,133,sent?'green':'orange');text(p,'Para',name+' · martes 24 de noviembre de 2026 · '+t,353,333,893,19,C.navy,true);rect(p,'Mensaje preparado',353,385,920,105,C.sky,11);text(p,'Texto','Hola, '+name+'. Le recordamos su cita odontológica del martes 24/11 a las '+t+'. ¡Le esperamos!',367,406,884,16,C.text);if(!sent)button(p,'Marcar como enviado',354,557,266,49,'primary',otherSent?'P02_BOTH_SENT':who==='MARIA'?'P02_MARIA_SENT':'P02_PABLO_SENT');else button(p,'Volver al inicio',354,557,266,49,'primary',otherSent?'P02_BOTH_SENT':who==='MARIA'?'P02_MARIA_SENT':'P02_PABLO_SENT');button(p,'Ver historial',636,557,218,49,'secondary',who==='MARIA'?'P05_MARIA':'P05_PABLO');return p;}
reminder('REMINDER_MARIA','MARIA');reminder('REMINDER_PABLO','PABLO');
reminder('REMINDER_MARIA_AFTER_PABLO','MARIA',false,true);reminder('REMINDER_PABLO_AFTER_MARIA','PABLO',false,true);
reminder('REMINDER_MARIA_SENT','MARIA',true);reminder('REMINDER_PABLO_SENT','PABLO',true);reminder('REMINDER_MARIA_BOTH_SENT','MARIA',true,true);reminder('REMINDER_PABLO_BOTH_SENT','PABLO',true,true);

function agenda(key='P03',booked=false){
 let p=screen(key,'Agenda','P03','Lunes a sábado · 08:30–19:00 · descanso 13:00–14:00');
 panel(p,'Semana del 23 al 28 de noviembre',272,202,1129,691);
 button(p,'Nueva cita',1223,232,161,43,'primary','P04');button(p,'Atención sin cita',1011,232,195,43,'soft','P04_WALKIN');
 const xs=[397,562,727,892,1057,1222]; const cw=151;
 ['Lun 23','Mar 24','Mié 25','Jue 26','Vie 27','Sáb 28'].forEach((s,i)=>{rect(p,'Día',xs[i],300,cw,33,i===1?C.pale:C.sky,7);text(p,'Nombre día',s,xs[i]+3,306,cw-6,13,i===1?C.teal:C.text,true,'CENTER');});
 const start=8*60+30,firstY=349,step=23;
 for(let j=0;j<=21;j++) {let mins=start+j*30,h=Math.floor(mins/60),m=mins%60;let t=String(h).padStart(2,'0')+':'+String(m).padStart(2,'0'),y=firstY+j*step;text(p,'Escala de hora · '+t,t,307,y+2,77,11,C.muted,j%2===0);rule(p,391,y+21,989);}
 let lunch=firstY+9*step;rect(p,'Bloque almuerzo 13:00-14:00',391,lunch,988,2*step,C.gray,5);text(p,'Bloque almuerzo','13:00–14:00 · Almuerzo · No reservable',646,lunch+15,525,12,C.muted,true,'CENTER');
 function slot(dayIdx,t,label,kind='blue',dest=null){let [h,m]=t.split(':').map(Number);let idx=(h*60+m-start)/30;let x=xs[dayIdx],y=firstY+idx*step;let bg=kind==='orange'?C.orangebg:kind==='green'?C.greenbg:C.sky,fg=kind==='orange'?C.orange:kind==='green'?C.green:C.navy;let f=frame(p,'Cita · '+t+' · '+label,x,y,cw,22,bg,5);text(f,'Hora y paciente',t+' · '+label,5,4,cw-10,11,fg,true);bind(f,dest);}
 MON_APPOINTMENTS.forEach(r=>slot(0,r.t,r.person.split(' ')[0],r.paid?'green':'blue',r.person==='Ana Morales'?'P07':r.person==='Carla Torres'?'P07_CARLA':null));
 TUE_APPOINTMENTS.forEach(r=>slot(1,r.t,r.person.split(' ')[0],'orange',r.t==='10:00'?'P04_CONFLICT':'P05_PABLO'));
 if(booked)slot(1,'11:30','Beatriz','green','P04_READY');
 text(p,'Leyenda','Verde: atendida o registrada · Naranja: ocupada · Azul: programada',408,856,930,12,C.muted);
 return p;
}
agenda();agenda('AGENDA_BOOKED',true);
// Estados de selección para un prototipo Figma sin campos de texto ejecutables.
const BK_PAT=['','Beatriz Vega','Lucía Ramírez'],BK_SRV=['','Limpieza dental · $35.00'],BK_HOUR=['','10:00','11:30','13:00'];
function bk(pa,sv,hr,menu=''){if(!pa&&!sv&&!hr&&!menu)return 'P04';if(pa===1&&sv===1&&hr===2&&!menu)return 'P04_READY';if(pa===1&&sv===1&&hr===1&&!menu)return 'P04_CONFLICT';if(pa===1&&sv===1&&hr===3&&!menu)return 'P04_LUNCH';return 'P04_B_'+pa+sv+hr+'_'+(menu||'MAIN').toUpperCase();}
function booking(pa,sv,hr,menu='',key=null,walkin=false,required=false){key=key||bk(pa,sv,hr,menu);let patientName=BK_PAT[pa],service=BK_SRV[sv],hour=BK_HOUR[hr],conflict=hr===1,lunch=hr===3;let p=screen(key,walkin?'Atención sin cita':'Nueva cita','P03','Complete los datos para registrar la atención.');
 panel(p,'Datos de la cita',272,207,754,599);
 field(p,'Paciente *',patientName,299,261,320,{to:bk(pa,sv,hr,'PATIENT'),dropdown:true});
 button(p,'+ Nuevo paciente',500,350,172,34,'secondary','NEW_PATIENT',12);
 field(p,'Servicio *',service,671,261,322,{to:bk(pa,sv,hr,'SERVICE'),dropdown:true});
 field(p,'Fecha *','Martes 24/11/2026',299,402,320);
 field(p,'Hora *',hour,671,402,322,{to:bk(pa,sv,hr,'HOUR'),dropdown:true,invalid:conflict||lunch,help:conflict?'Horario ocupado. Seleccione otra hora.':lunch?'El consultorio cierra de 13:00 a 14:00.':''});
 field(p,'Duración referencial','45 minutos',299,517,320);field(p,'Estado','Programada',671,517,322);
 if(required)message(p,'Complete paciente, servicio y hora antes de continuar.',298,639,694);
 else if(conflict)message(p,'Este horario ya está ocupado.',298,639,694);
 else if(lunch)message(p,'No se permiten citas durante el almuerzo.',298,639,694);
 else message(p,'Revise los datos antes de confirmar.',298,639,694,'info');
 button(p,'Cancelar',299,735,187,45,'secondary','P03');button(p,'Agendar cita',755,735,237,45,'primary',pa&&sv&&hr===2?'P04_SUCCESS':(conflict||lunch)?key:'P04_REQUIRED');
 panel(p,'Horarios del día',1043,207,359,397);
 [['10:00 · María Pérez','Ocupado','orange'],['11:30 · Disponible','Libre','green'],['12:30 · Pablo Solís','Ocupado','orange'],['13:00–14:00 · Almuerzo','Cerrado','gray']].forEach((r,i)=>{let yy=280+75*i;text(p,'Hora',r[0],1064,yy,265,14,C.text,true);pill(p,r[1],1280,yy-7,102,r[2]);if(i!==3)rule(p,1063,yy+45,313);});
 if(menu==='PATIENT'){let d=frame(p,'Seleccionar paciente',300,362,327,224,C.white,12,C.line);text(d,'Título','Seleccionar paciente',14,14,291,14,C.navy,true);button(d,'Beatriz Vega',12,47,303,43,'soft',bk(1,sv,hr));button(d,'Lucía Ramírez',12,99,303,43,'secondary',bk(2,sv,hr));button(d,'+ Nuevo paciente',12,151,303,43,'secondary','NEW_PATIENT');}
 if(menu==='SERVICE'){let d=frame(p,'Seleccionar servicio',670,360,324,172,C.white,12,C.line);text(d,'Título','Seleccionar servicio',14,12,286,14,C.navy,true);button(d,'Limpieza dental · $35',12,45,296,44,'soft',bk(pa,1,hr));button(d,'Ver catálogo de servicios',12,101,296,43,'secondary','P09');}
 if(menu==='HOUR'){let d=frame(p,'Seleccionar hora',668,492,326,234,C.white,12,C.line);text(d,'Título','Seleccione un horario',13,13,300,13,C.navy,true);button(d,'10:00',12,42,138,39,'secondary',bk(pa,sv,1));pill(d,'Ocupado',168,48,143,'orange');button(d,'11:30',12,94,138,39,'secondary',bk(pa,sv,2));pill(d,'Libre',168,100,143,'green');button(d,'13:00',12,146,138,39,'secondary',bk(pa,sv,3));pill(d,'Almuerzo',168,152,143,'gray');}
 return p;}
for(let pa=0;pa<=2;pa++)for(let sv=0;sv<=1;sv++)for(let hr=0;hr<=3;hr++)for(let menu of ['','PATIENT','SERVICE','HOUR'])booking(pa,sv,hr,menu);
booking(0,0,0,'','P04_REQUIRED',false,true);booking(1,1,2,'','P04_WALKIN',true);
{let p=screen('P04_SUCCESS','Cita agendada','P03','Confirmación de la cita');panel(p,'Cita creada correctamente',369,223,949,444);rect(p,'Marca de éxito',773,278,91,91,C.greenbg,46);text(p,'Check','✓',796,292,43,45,C.green,true,'CENTER');text(p,'Éxito','¡Cita agendada!',566,394,555,30,C.navy,true,'CENTER');text(p,'Detalle','Beatriz Vega · Limpieza dental · martes 24 de noviembre, 11:30',479,455,725,16,C.text,false,'CENTER');button(p,'Ver cita en agenda',580,559,285,50,'primary','AGENDA_BOOKED');button(p,'Ir al inicio',884,559,217,50,'secondary','P02');}
function newPatient(key='NEW_PATIENT',state='blank'){
 let p=screen(key,'Nuevo paciente','P05','Complete los datos de identificación y contacto');panel(p,'Datos del nuevo paciente',272,206,938,558);
 let named=state!=='blank'&&state!=='required',phone=['good','saved'].includes(state)?'0987654321':state==='bad'?'1234':'',invalid=state==='bad';
 field(p,'Nombres *',named?'Lucía Ramírez':'',299,272,423,{to:'NEW_PATIENT_NAME'});
 field(p,'Teléfono *',phone,749,272,421,{to:'NEW_PATIENT_PHONE',invalid,help:invalid?'El teléfono debe comenzar por 09 y tener 10 dígitos.':''});
 field(p,'Fecha de nacimiento','',299,393,423,{placeholder:true});field(p,'Correo','',749,393,421,{placeholder:true});
 if(state==='required')message(p,'Introduzca nombres y teléfono para continuar.',300,522,868);if(invalid)message(p,'Corrija el número antes de guardar.',300,522,868);
 button(p,'Cancelar',301,676,192,44,'secondary','P04');button(p,'Guardar paciente',910,676,265,44,'primary',state==='good'?'NEW_PATIENT_SAVED':state==='bad'?'NEW_PATIENT_BAD':'NEW_PATIENT_REQUIRED');return p;
}
newPatient();newPatient('NEW_PATIENT_REQUIRED','required');newPatient('NEW_PATIENT_NAME','named');newPatient('NEW_PATIENT_BAD','bad');newPatient('NEW_PATIENT_GOOD','good');
{let p=newPatient('NEW_PATIENT_PHONE','named');let d=frame(p,'Opciones de teléfono',746,364,422,173,C.white,12,C.line);text(d,'Título','Teléfono',17,13,375,14,C.navy,true);button(d,'1234',15,50,178,43,'secondary','NEW_PATIENT_BAD');button(d,'0987654321',209,50,198,43,'soft','NEW_PATIENT_GOOD');}
{let p=screen('NEW_PATIENT_SAVED','Paciente registrado','P05','Registro confirmado');panel(p,'Nuevo paciente guardado',372,229,951,430);pill(p,'Guardado',782,282,134,'green');text(p,'Mensaje','Lucía Ramírez fue registrada correctamente.',499,392,705,23,C.navy,true,'CENTER');button(p,'Agendar cita',630,535,292,49,'primary',bk(2,0,0));}

function patient(key='P05',paid=false,name='Ana Morales'){
let p=screen(key,'Ficha del paciente','P05','Datos de contacto e historial de atención');panel(p,'Paciente · '+name,272,209,751,577);
field(p,'Nombres *',name,297,270,326);field(p,'Teléfono *',name==='Pablo Solís'?'0998887776':name==='María Pérez'?'0995554433':'0987654321',655,270,326);field(p,'Correo',name==='Pablo Solís'?'pablo@example.com':name==='María Pérez'?'maria@example.com':'ana.demo@example.com',297,384,326);field(p,'Fecha de nacimiento',name==='Pablo Solís'?'02/03/1992':name==='María Pérez'?'05/05/1990':'13/07/1993',655,384,326);
text(p,'Historial','Historial de citas y pagos',298,510,520,20,C.navy,true);rule(p,298,547,675);text(p,'Fila 1',name==='Pablo Solís'?'24/11 · 12:30 · Control general':name==='María Pérez'?'24/11 · 10:00 · Limpieza dental':'23/11 · 15:00 · Limpieza dental',300,571,475,14,C.text,true);pill(p,paid?'Pagado $35':'Pendiente',801,563,176,paid?'green':'orange');text(p,'Fila 2','14/10 · 09:00 · Control general',300,633,471,14,C.text,true);pill(p,'Pagado $20',801,626,176,'green');
button(p,'Historia clínica',298,710,226,44,'soft','P06');button(p,'Editar datos',540,710,188,44,'secondary','P05_EDIT');panel(p,'Accesos rápidos',1042,209,358,266);button(p,'Ver agenda',1062,282,310,43,'secondary','P03');button(p,'Volver al inicio',1062,339,310,43,'secondary','P02');return p;}
patient();patient('PATIENT_PAID',true);patient('P05_PABLO',false,'Pablo Solís');patient('P05_MARIA',false,'María Pérez');
function editPatient(key,mode){let bad=mode==='bad'||mode==='error';let p=screen(key,'Editar paciente','P05','Actualice los datos de identificación y contacto');panel(p,'Información del paciente',272,208,850,553);
field(p,'Nombres *','Ana Morales',302,273,373);field(p,'Teléfono *',bad?'1234':'0987654321',705,273,370,{invalid:mode==='error',help:mode==='error'?'El teléfono debe empezar por 09 y tener 10 dígitos.':'',to:'P05_PHONE_PICK'});
field(p,'Fecha de nacimiento','13/07/1993',302,387,373);field(p,'Correo','ana.demo@example.com',705,387,370);
if(mode==='error')message(p,'Corrija el número antes de guardar.',304,514,766);button(p,'Cancelar',303,680,178,47,'secondary','P05');button(p,'Guardar cambios',809,680,264,47,'primary',bad?'P05_PHONE_ERROR':'P05_SAVED');return p;}
editPatient('P05_EDIT','good');editPatient('P05_PHONE_BAD','bad');editPatient('P05_PHONE_ERROR','error');
{let p=screen('P05_PHONE_PICK','Editar paciente','P05','Actualice los datos de identificación y contacto');panel(p,'Información del paciente',272,208,850,553);field(p,'Nombres *','Ana Morales',302,273,373);field(p,'Teléfono *','',705,273,370,{placeholder:true});field(p,'Fecha de nacimiento','13/07/1993',302,387,373);field(p,'Correo','ana.demo@example.com',705,387,370);let d=frame(p,'Editar teléfono',705,379,370,184,C.white,11,C.line);text(d,'Título','Teléfono',16,14,333,14,C.navy,true);button(d,'1234',14,49,159,42,'secondary','P05_PHONE_BAD');button(d,'0987654321',185,49,169,42,'secondary','P05_EDIT');button(p,'Cancelar',302,680,177,46,'secondary','P05');}

{let p=screen('P05_SAVED','Datos actualizados','P05','Cambios guardados');panel(p,'Paciente actualizado',389,244,903,372);pill(p,'Guardado',747,289,158,'green');text(p,'Mensaje','Los datos del paciente se actualizaron.',524,409,643,23,C.navy,true,'CENTER');button(p,'Volver a la ficha',615,514,297,49,'primary','P05');}
function clinical(key='P06',newNote=false,added=false){let p=screen(key,'Historia clínica','P05','Historia clínica de Ana Morales');panel(p,'Información clínica',272,207,1129,571);pill(p,'Acceso autorizado',1156,232,217,'green');field(p,'Antecedentes médicos','Sin antecedentes relevantes',298,281,500);field(p,'Alergias','No reportadas',842,281,500);field(p,'Medicación actual','No reportada',298,396,500);field(p,'Consentimiento','Registrado',842,396,500);text(p,'Notas','Notas por atención',297,525,732,19,C.navy,true);rect(p,'Nota previa',298,565,1049,74,C.sky,10);text(p,'Fecha','14/10/2026 · Control general',313,582,904,15,C.navy,true);text(p,'Nota anterior','Se recomendó revisión preventiva.',314,612,961,13,C.text);
if(added){rect(p,'Nota nueva',298,646,1049,64,C.greenbg,9);text(p,'Fecha nueva','23/11/2026 · Limpieza dental',313,657,928,14,C.navy,true);text(p,'Contenido nuevo','Paciente sin molestias posteriores.',313,684,903,13,C.text);}
if(newNote){let d=frame(p,'Nueva nota',585,475,680,267,C.white,14,C.line);text(d,'Título','Agregar nota de atención',24,20,584,19,C.navy,true);field(d,'Fecha','23/11/2026',25,75,282);field(d,'Nota','Paciente sin molestias posteriores.',334,75,305);button(d,'Cancelar',25,196,167,41,'secondary','P06');button(d,'Guardar nota',431,196,225,41,'primary','CLINICAL_SAVED');}
button(p,'Volver a la ficha',298,800,236,44,'secondary','P05');if(!newNote)button(p,'Agregar nota',1091,797,257,43,'primary','CLINICAL_ADD');return p;}
clinical();clinical('CLINICAL_ADD',true);clinical('CLINICAL_SAVED',false,true);
// Ficha de cada paciente con pantalla propia; Carla Torres no tiene ficha en el prototipo.
const FICHAS={'Ana Morales':'P05','María Pérez':'P05_MARIA','Pablo Solís':'P05_PABLO'};
function payment(key='P07',state='blank',patientName='Ana Morales',service='Limpieza dental',price=35,yes=false){let invalid=state==='error';let value=state==='blank'?'':state==='zero'||state==='error'?'0.00':price.toFixed(2);let p=screen(key,'Registrar cobro','P07','Cita programada · pago previo a la atención');
panel(p,'Cobro · cita de '+patientName,273,207,770,553);pill(p,'Programada',838,228,170,'teal');field(p,'Paciente',patientName,298,284,345);field(p,'Servicio',service,677,284,340);field(p,'Precio sugerido','USD '+price.toFixed(2),298,398,345);field(p,'Medio de pago','Efectivo',677,398,340);field(p,'Monto recibido *',value,298,512,345,{invalid,help:invalid?'El monto debe ser mayor que cero.':'',to:key.startsWith('P07_CARLA')?'P07_CARLA_AMOUNT':yes?'P07_AMOUNT_YES':'P07_AMOUNT'});field(p,'Tratamiento de varias sesiones',yes?'Sí':'No',677,512,340,{to:yes?'P07_VALID':'P07_SESSIONS_YES'});
if(invalid)message(p,'Introduzca un monto mayor que cero.',297,607,718);button(p,'Cancelar',299,693,195,47,'secondary','P02');let isGood=state==='valid';button(p,'Registrar pago',779,693,243,47,'primary',isGood?(key.startsWith('P07_CARLA')?'P07_CARLA_SUCCESS':'P07_SUCCESS'):(key.startsWith('P07_CARLA')?'P07_CARLA_INVALID':'P07_INVALID'));
panel(p,'Resumen del cobro',1061,207,339,346);text(p,'Total','Importe a pagar',1083,288,280,15,C.muted);text(p,'Monto','$'+price.toFixed(2),1082,329,268,36,C.navy,true);rule(p,1083,401,286);text(p,'Detalle','Efectivo',1083,423,237,14,C.text);if(FICHAS[patientName])button(p,'Ver ficha del paciente',1079,592,295,46,'soft',FICHAS[patientName]);return p;}
payment();payment('P07_ZERO','zero');payment('P07_INVALID','error');payment('P07_VALID','valid');payment('P07_SESSIONS_YES','blank','Ana Morales','Limpieza dental',35,true);
payment('P07_CARLA','blank','Carla Torres','Control general',20);payment('P07_CARLA_VALID','valid','Carla Torres','Control general',20);
payment('P07_CARLA_ZERO','zero','Carla Torres','Control general',20);
payment('P07_CARLA_INVALID','error','Carla Torres','Control general',20);
function amtModal(key,price=35,carla=false){let p=payment(key,'blank',carla?'Carla Torres':'Ana Morales',carla?'Revisión':'Limpieza dental',price);let m=frame(p,'Selector de monto',297,473,346,228,C.white,14,C.line);text(m,'Título selector','Monto recibido (USD)',19,17,301,17,C.navy,true);text(m,'Ayuda','Seleccione el importe para registrar.',19,50,300,12,C.muted);button(m,'0.00',17,92,145,48,'secondary',carla?'P07_CARLA_ZERO':'P07_ZERO');button(m,price.toFixed(2),183,92,146,48,'primary',carla?'P07_CARLA_VALID':'P07_VALID');button(m,'Cancelar',19,165,309,42,'secondary',carla?'P07_CARLA':'P07');return p;}
amtModal('P07_AMOUNT');amtModal('P07_CARLA_AMOUNT',20,true);
{let p=payment('P07_AMOUNT_YES','blank','Ana Morales','Limpieza dental',35,true);let m=frame(p,'Selector de monto',297,473,346,228,C.white,14,C.line);text(m,'Título selector','Monto recibido (USD)',19,17,301,17,C.navy,true);button(m,'0.00',17,92,145,48,'secondary','P07_ZERO');button(m,'35.00',183,92,146,48,'primary','P07_SESSIONS_YES_VALID');button(m,'Cancelar',19,165,309,42,'secondary','P07_SESSIONS_YES');}
payment('P07_SESSIONS_YES_VALID','valid','Ana Morales','Limpieza dental',35,true);
function paymentSuccess(key,patientName='Ana Morales',service='Limpieza dental',cost=35,target='PATIENT_PAID'){let p=screen(key,'Pago registrado','P07','Confirmación del pago');panel(p,'Cobro registrado correctamente',369,224,949,442);rect(p,'Sello de éxito',778,274,92,92,C.greenbg,46);text(p,'Check','✓',799,288,45,45,C.green,true,'CENTER');text(p,'Título','¡Pago registrado!',588,395,542,30,C.navy,true,'CENTER');text(p,'Detalle',patientName+' · '+service+' · $'+cost.toFixed(2)+' en efectivo',504,461,674,16,C.text,false,'CENTER');button(p,'Ver pago en historial',587,560,300,49,'primary',target);button(p,'Volver al inicio',906,560,210,49,'secondary',key==='P07_CARLA_SUCCESS'?'P02':'P02_ANA_PAID');}
paymentSuccess('P07_SUCCESS');paymentSuccess('P07_CARLA_SUCCESS','Carla Torres','Control general',20,'P02');
{let p=screen('P07_ALREADY_PAID','Cobro existente','P07','Estado del pago de esta cita');panel(p,'Este pago ya fue registrado',380,219,916,455);pill(p,'Pagado',756,272,157,'green');text(p,'Aviso','No se puede registrar un segundo cobro para la misma cita.',448,385,778,22,C.navy,true,'CENTER');text(p,'Aviso secundario','Consulte el historial antes de realizar otra operación.',463,433,733,15,C.muted,false,'CENTER');button(p,'Consultar pagos',570,555,326,48,'primary','PATIENT_PAID');button(p,'Volver al inicio',915,555,220,48,'secondary','P02');}
{let p=screen('P08','Reportes','P08','Resumen de actividad del consultorio');panel(p,'Cierre de caja del día',273,212,349,150);text(p,'Caja','$135.00',297,267,280,35,C.navy,true);panel(p,'Ingresos de noviembre',642,212,348,150);text(p,'Ingresos','$2,130.00',667,267,282,35,C.navy,true);panel(p,'Inasistencias de noviembre',1008,212,395,150);text(p,'Inasistencias','4',1034,267,210,35,C.navy,true);panel(p,'Servicios más solicitados',273,387,1129,357);let data=[['Limpieza dental',16,300],['Control general',13,243],['Resina simple',9,167],['Extracción simple',6,112]];data.forEach((v,i)=>{let y=460+i*64;text(p,'Servicio',v[0],300,y,242,15,C.text,true);rect(p,'Base barra',562,y,682,25,C.sky,10);rect(p,'Barra',562,y,v[2]*2.05,25,i===0?C.teal:'#6CB6AE',10);text(p,'Cantidad',v[1]+' atenciones',1261,y,120,13,C.muted,true);});}
function catalog(key='P09',added=false){let p=screen(key,'Servicios','P09','Catálogo de servicios del consultorio');panel(p,'Servicios odontológicos',272,210,1128,575);const xs=[299,673,884,1130];['SERVICIO','PRECIO','DURACIÓN REF.','ESTADO'].forEach((t,i)=>text(p,'Encabezado',t,xs[i],280,[350,190,220,134][i],12,C.muted,true));rule(p,299,320,1066);let rows=[['Limpieza dental','$35.00','45 min','Activo'],['Control general','$20.00','30 min','Activo'],['Resina simple','$50.00','60 min','Activo'],['Extracción simple','$65.00','60 min','Activo']];if(added)rows.push(['Fluorización','$25.00','30 min','Activo']);rows.forEach((r,i)=>{let y=347+i*67;text(p,'Servicio',r[0],xs[0],y,328,14,C.navy,true);text(p,'Precio',r[1],xs[1],y,130,14,C.text);text(p,'Duración',r[2],xs[2],y,141,14,C.text);pill(p,r[3],xs[3],y-7,112,'green');button(p,'Editar',1274,y-10,96,36,'secondary','SERVICE_EDIT',12);rule(p,300,y+44,1063);});button(p,'Nuevo servicio',300,729,223,43,'primary','SERVICE_NEW');button(p,'Agendar cita',1157,729,216,43,'secondary','P04');return p;}
catalog();catalog('SERVICE_CATALOG_SAVED',true);
function serviceForm(key,mode='new'){let isErr=mode==='invalid',valid=mode==='valid',editing=mode==='edit';let p=screen(key,editing?'Editar servicio':'Nuevo servicio','P09','Ingrese los datos del servicio.');panel(p,editing?'Editar datos del servicio':'Datos del servicio',273,207,910,522);field(p,'Nombre *',editing?'Limpieza dental':'Fluorización',302,287,401);field(p,'Precio USD *',editing?'35.00':valid?'25.00':'0.00',742,287,408,{invalid:isErr,help:isErr?'El precio debe ser mayor que cero.':'',to:editing?'SERVICE_VALID':'SERVICE_PRICE_PICK'});field(p,'Duración referencial',editing?'45 minutos':'30 minutos',302,405,401);field(p,'Estado',editing?'Activo':'Activo',742,405,408);if(isErr)message(p,'No se puede guardar un precio igual a cero.',303,535,845);button(p,'Cancelar',304,648,207,46,'secondary','P09');button(p,'Guardar servicio',896,648,253,46,'primary',editing?'P09':valid?'SERVICE_CATALOG_SAVED':'SERVICE_INVALID');return p;}
serviceForm('SERVICE_NEW');serviceForm('SERVICE_INVALID','invalid');serviceForm('SERVICE_VALID','valid');serviceForm('SERVICE_EDIT','edit');
{let p=serviceForm('SERVICE_PRICE_PICK','new');let d=frame(p,'Selector de precio',735,382,413,171,C.white,13,C.line);text(d,'Selección del precio','Precio (USD)',15,15,381,14,C.navy,true);button(d,'0.00',14,55,172,44,'secondary','SERVICE_INVALID');button(d,'25.00',209,55,183,44,'primary','SERVICE_VALID');}
let connected=0,errors=[];for(const it of LINKS){let target=PAGES[it.key];if(!target){errors.push('Destino inexistente: '+it.key);continue;}try{await it.node.setReactionsAsync([{trigger:{type:'ON_CLICK'},actions:[{type:'NODE',navigation:'NAVIGATE',destinationId:target.id,transition:null}]}]);connected++;}catch(e){errors.push(it.key+' '+e.message);}}
figma.currentPage.selection=[PAGES.P01];figma.viewport.scrollAndZoomIntoView([PAGES.P01]);figma.notify('DentaGest V3 · '+seq+' pantallas/estados · '+connected+' enlaces · '+errors.length+' errores.',{timeout:10000});if(errors.length)console.warn(errors);figma.closePlugin();
})().catch(e=>{console.error(e);figma.notify('No se pudo crear el prototipo: '+e.message,{error:true,timeout:15000});figma.closePlugin();});
