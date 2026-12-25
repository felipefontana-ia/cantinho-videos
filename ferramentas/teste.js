// Confere as regras dos grupos e da hora do soninho. Uso, na pasta do projeto:  node ferramentas/teste.js
const s=require('fs').readFileSync('index.html','utf8');
const cut=(a,b)=>s.slice(s.indexOf(a),s.indexOf(b,s.indexOf(a)));
const S={lists:[],videos:[],night:null}, visible=()=>S.videos;
eval((cut('const GROUPS','let group')+';globalThis.T={inNight,guess,groupOf,cleanNight}').replace(/^const /gm,'var '));
const at=(h,m)=>new Date(2026,11,23,h,m);let bad=0;const eq=(n,a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b)){bad++;console.log('FALHOU',n,a,b)}};
S.night={on:true,from:'19:30',to:'06:00'};
for(const [h,m,e] of [[19,29,false],[19,30,true],[23,59,true],[0,0,true],[5,59,true],[6,0,false],[12,0,false]])eq(h+':'+m,T.inNight(at(h,m)),e);
S.night={on:true,from:'13:00',to:'15:00'};eq('tarde',[12,13,14,15].map(h=>T.inNight(at(h,0))),[false,true,true,false]);
S.night={on:false,from:'19:30',to:'06:00'};eq('off',T.inNight(at(22,0)),false);
for(const [t,b,e] of [['Pula Pipoquinha - Bob Zoom',,'musica'],['O Sapo não lava o pé - Galinha Pintadinha',,'bichos'],['Mariana Conta - Galinha Pintadinha',,'musica'],['Peppa Pig Português - A Poça de Lama',,'desenho'],['Canção de Ninar',,'soninho'],['Vídeo do aniversário',,''],['Bluey está evitando a hora de dormir',,'desenho'],['Pocoyo - Relaxamento para dormir',,'soninho'],['Smilingüido - Dia de Chuva',,'crista'],['Rei Davi - 3 Palavrinhas',,'crista'],['Canção de Ninar com Jesus',,'soninho'],['Dia de Chuva','crista','crista'],['O Pato quer dormir','desenho','desenho'],['Os três porquinhos - contação de histórias',,'historia'],['Aprenda as cores',,'aprender'],['Fazendo bolo | Palavra Cantada',,'musica']])eq(t,T.guess(t,b),e);
S.lists=[{id:'L',g:'bichos'}];eq('herda',T.groupOf({list:'L',title:'x'}),'bichos');eq('individual',T.groupOf({list:'L',title:'x',g:''}),'');
console.log(bad?bad+' falhas':'tudo certo');
