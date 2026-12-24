/* Navigation et exercices sans serveur ni dépendance à l'exécution. */
const {modules, tables, diagrams, references, quiz, oral} = study;
const main = document.querySelector('#main');
const navigation = document.querySelector('#navigation');
const dialog = document.querySelector('#search-dialog');
const search = document.querySelector('#search');
const results = document.querySelector('#search-results');
const notice = document.querySelector('#notice');
const utility = [['pipeline','Pipelines et schémas','workflow'],['soutenance','Questions du professeur','messages-square'],['quiz','Quiz final','circle-help'],['references','Références','book-open']];
const narrowScreen = window.matchMedia('(max-width: 850px)');
const prefix = 'docuflow-study:';
let current = '';
let noticeTimer;
let mobileMenu = false;

const escapeHTML = value => String(value).replace(/[&<>"']/g, mark => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[mark]));
const icon = name => '<svg aria-hidden="true" viewBox="0 0 24 24">'+(studyIcons[name]??'')+'</svg>';
const number = index => String(index + 1).padStart(2,'0');
const normalize = value => value.toLowerCase().normalize('NFD').replace(/\p{Diacritic}/gu,'');
const moduleLink = index => '#'+modules[index][0];
const target = (id, index) => id+'--'+index;
function load(key, fallback) {
  try {return JSON.parse(localStorage.getItem(prefix+key)) ?? fallback;} catch {return fallback;}
}
function save(key, value) {
  try {localStorage.setItem(prefix+key, JSON.stringify(value));} catch { /* La lecture fonctionne sans stockage. */ }
}
const complete = new Set(load('complete', []));
const flashStates = new Map();

function updateNavigation() {
  const count = modules.filter(module => complete.has(module[0])).length;
  document.querySelector('#progress').value = count;
  document.querySelector('#progress-label').textContent = count+' / 8';
  const item = (id, label, glyph, extra = '') => '<a href="#'+id+'" '+(id===current?'aria-current="page"':'')+'>'+icon(glyph)+'<span>'+label+'</span>'+extra+'</a>';
  navigation.innerHTML = item('accueil','Vue d’ensemble','house')+'<p class="nav-label">Modules</p>'+
    modules.map(([id,title,,glyph], i)=>item(id,title,glyph,'<small>'+(complete.has(id)?icon('check'):number(i))+'</small>')).join('')+
    '<p class="nav-label">Soutenance</p>'+utility.map(itemData=>item(...itemData)).join('');
}
function setMenu(open) {
  mobileMenu=open && narrowScreen.matches;
  document.body.classList.toggle('menu-open',mobileMenu);
  document.querySelector('#menu').setAttribute('aria-expanded',String(mobileMenu));
  document.querySelector('#sidebar').inert=narrowScreen.matches && !mobileMenu;
}
function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  const button=document.querySelector('#theme-button');
  button.innerHTML=icon(theme==='light'?'moon':'sun');
  button.setAttribute('aria-label',theme==='light'?'Activer le mode sombre':'Activer le mode clair');
  save('theme',theme);
}
function heading(title, subtitle, label='DocuFlow AI') {
  return '<header class="page-title"><p class="eyebrow">'+label+'</p><h1>'+title+'</h1><p>'+subtitle+'</p></header>';
}
function flow(title, steps, caption, tone='') {
  return '<figure class="flow-panel '+tone+'"><figcaption><strong>'+title+'</strong><span>'+caption+'</span></figcaption><ol class="flow">'+
    steps.map(step=>'<li><span>'+escapeHTML(step)+'</span></li>').join('')+'</ol></figure>';
}
const real = ['Push ou PR','Job quality','Ruff + Pytest','Frontend + k6','Job containers','Images OCI','GHCR hors PR'];
const proposed = ['Développeur','GitHub','GitHub Actions','Ruff','Black','Pytest','Tests IA / RAGAS','MLflow','Docker','Déploiement','Monitoring'];

function home() {
  return '<section class="hero"><div class="hero-copy"><p class="eyebrow"><span class="pulse"></span> DOCUFLOW AI · MODULE DÉPLOIEMENT</p>'+
    '<h1>DevOps &amp; MLOps <span>The Complete Study Guide</span></h1>'+
    '<p class="keywords">CI/CD · GitHub Actions · Ruff · Black · Pytest · MLflow · RAGAS · Docker</p>'+
    '<p class="intro">Du commit à la mise en service. Révisez chaque outil, retrouvez son rôle dans DocuFlow AI et entraînez-vous à expliquer vos choix au professeur.</p>'+
    '<div class="hero-actions"><a class="button primary" href="#git">Commencer la révision '+icon('arrow-right')+'</a><a class="button" href="#pipeline">'+icon('workflow')+' Explorer le pipeline</a></div></div>'+
    '<div class="hero-art" aria-hidden="true"><svg viewBox="0 0 350 265" class="wires"><defs><pattern id="grid" width="18" height="18" patternUnits="userSpaceOnUse"><path d="M 18 0 L 0 0 0 18" fill="none" stroke="currentColor" stroke-opacity=".16"/></pattern></defs><rect width="350" height="265" fill="url(#grid)"/><path class="wire-main" d="M75 122H146M205 122H242Q252 122 252 112V61H278M205 122H278M205 122H242Q252 122 252 132V185H278"/><path class="wire-tail" d="M174 153V219M62 149V211H174M297 213V228H205"/><circle cx="111" cy="122" r="3"/><circle cx="252" cy="122" r="3"/><circle cx="174" cy="219" r="4"/></svg>'+
    [['git-branch','GIT','one'],['workflow','CI/CD','two'],['flask-conical','TESTS','three'],['chart-no-axes-combined','MLFLOW','four'],['boxes','DOCKER','five']].map(([glyph,label,cls])=>'<div class="art-node '+cls+'">'+icon(glyph)+'<span>'+label+'</span></div>').join('')+
    '<span class="art-caption">CODE <b>→</b> QUALITÉ <b>→</b> LIVRAISON</span></div></section>'+
    '<section aria-labelledby="module-title"><div class="section-head"><div><h2 id="module-title">Les modules de révision</h2><p>Concepts, exemples du dépôt, flashcards et quiz par chapitre.</p></div><a href="#quiz" class="muted-link">Quiz final '+icon('arrow-right')+'</a></div>'+
    '<div class="module-grid">'+modules.map(([id,title,sub,glyph], i)=>'<a class="module-card color-'+(i%4)+'" href="#'+id+'"><span class="module-line"><span class="tile-icon">'+icon(glyph)+'</span><small>'+number(i)+'</small></span><h3>'+title+'</h3><p>'+sub+'</p><span class="module-foot">'+(complete.has(id)?'Révisé':'Ouvrir le module')+icon('arrow-right')+'</span></a>').join('')+
    '</div></section>'+flow('Pipeline configuré dans le dépôt',real,'Le job  containers  attend le job  quality. SonarQube est conditionnel.','actual');
}

function conceptCard(card,id,index,moduleIndex) {
  const [title,definition,why,how,example,code,takeaway]=card;
  const fields=[['Définition',definition],['Pourquoi ?',why],['Comment ?',how],['Dans notre projet',example]];
  const question=oral[[0,9,5,13,7,8,14,20][moduleIndex]];
  return '<details class="concept" id="'+target(id,index)+'" '+(index===0?'open':'')+'><summary><span class="tile-icon">'+icon('book-open')+'</span><span>'+title+'</span>'+icon('chevron-down')+'</summary>'+
    '<div class="concept-body">'+fields.map(([label,value],i)=>'<div class="concept-part part-'+i+'"><h3>'+label+'</h3><p>'+value+'</p></div>').join('')+
    (code?'<div class="codebox"><div><span>Exemple de code</span><button type="button" class="compact" data-copy>'+icon('copy')+' Copier</button></div><pre><code>'+escapeHTML(code)+'</code></pre></div>':'')+
    '<div class="takeaway">'+icon('check')+'<div><strong>À retenir</strong><p>'+takeaway+'</p></div></div>'+
    '<details class="teacher"><summary>Question du professeur · '+(index===0?question[1]:'Comment expliquer « '+title+' » en une phrase ?')+'</summary><p>'+(index===0?question[2]:takeaway)+'</p></details></div></details>';
}
function quizMarkup(questions, id) {
  return '<form class="quiz-form" data-quiz="'+id+'"><div class="quiz-list">'+questions.map(([,question,choices],i)=>
    '<fieldset><legend><span>'+number(i)+'</span>'+question+'</legend><div class="choices">'+choices.map((answer,j)=>
      '<label><input type="radio" name="q'+i+'" value="'+j+'" required> <span>'+answer+'</span></label>').join('')+
    '</div><p class="correction" hidden></p></fieldset>').join('')+
    '</div><div class="quiz-actions"><button type="submit" class="primary">Voir le score '+icon('arrow-right')+'</button><button type="reset">Recommencer</button><output class="score" aria-live="polite"></output></div></form>';
}
function flashCard(id) {
  const cards=modules.find(module=>module[0]===id)[4];
  const state=flashStates.get(id) ?? {index:0,revealed:false};
  return '<div class="flashcard"><div class="flash-head"><span>Carte '+(state.index+1)+' / '+cards.length+'</span><span>'+(state.revealed?'RÉPONSE':'CONCEPT')+'</span></div><p aria-live="polite">'+cards[state.index][state.revealed?1:0]+'</p>'+
    '<div class="flash-actions"><button type="button" data-flash="prev" aria-label="Carte précédente">'+icon('arrow-left')+'</button><button type="button" data-flash="flip">'+(state.revealed?'Voir le concept':'Révéler la définition')+'</button><button type="button" data-flash="next" aria-label="Carte suivante">'+icon('arrow-right')+'</button></div></div>';
}
function modulePage(index) {
  const [id,title,sub,,cards]=modules[index];
  return heading(title,sub,'MODULE '+number(index))+'<div class="chapter-links"><a href="#'+id+'--0">Concepts</a><a href="#'+id+'--flash">Flashcards</a><a href="#'+id+'--quiz">Quiz du module</a></div>'+
    '<div class="chapter-grid"><section aria-label="Fiches de concepts">'+cards.map((card,i)=>conceptCard(card,id,i,index)).join('')+
    '</section><section id="'+id+'--flash"><h2 class="minor-title">Flashcards</h2><div id="flash-host">'+flashCard(id)+'</div></section></div>'+
    '<section class="quiz-section" id="'+id+'--quiz"><h2>Quiz du module</h2><p class="muted">Choisissez une réponse par question, puis affichez le score.</p>'+
    quizMarkup(quiz.filter(question=>question[0]===index),id)+'</section>'+
    '<div class="module-end"><button class="primary" id="complete-button" type="button" aria-pressed="'+complete.has(id)+'">'+icon('check')+' '+(complete.has(id)?'Module révisé':'Marquer comme révisé')+'</button>'+
    '<a class="button" href="'+(index+1<modules.length?moduleLink(index+1):'#quiz')+'">'+(index+1<modules.length?'Module suivant':'Quiz final')+' '+icon('arrow-right')+'</a></div>';
}
function pipeline() {
  return heading('Pipelines et architecture','Suivez les étapes configurées puis comparez-les à une architecture de déploiement complète.','CI/CD · ARCHITECTURE')+
    flow('GitHub Actions · workflow configuré',real,'Les rapports sont téléversés même si une étape échoue. Les PR construisent sans publier sur GHCR.','actual')+
    flow('Chaîne DevOps et MLOps proposée',proposed,'Les étapes peuvent être réparties entre plusieurs jobs et environnements. Black, RAGAS en CI, le déploiement automatique et le monitoring centralisé sont des extensions.','proposal')+
    '<div class="status-panel"><h2>État de la vérification</h2><dl class="status-list"><dt>Exécuté localement</dt><dd>Docker Compose, Ruff, Pytest, Playwright, k6, SonarQube, RAGAS et MLflow.</dd><dt>Configuré</dt><dd>Déclencheurs, rapports et édition des images dans GitHub Actions. L’exécution sur GitHub reste à observer.</dd><dt>Proposé</dt><dd>Black ou des hooks pre-commit, Model Registry, tests RAGAS sur runner local, déploiement cible et monitoring centralisé.</dd></dl></div>'+
    diagrams.map(([title,steps,caption])=>steps.includes(' | ')?
      '<section class="relation">'+steps.split(' | ').map((line,i)=>flow(i===0?title:['','Livraison des images','Évaluation locale'][i],line.split(' → '),i===0?caption:'')).join('')+'</section>':flow(title,steps.split(' → '),caption)).join('')+
    '<h2 class="table-title">Comparatifs</h2>'+tables.map(([title,cols,rows])=>'<section class="table-panel"><h3>'+title+'</h3><div class="table-scroll"><table><thead><tr>'+cols.map(cell=>'<th scope="col">'+cell+'</th>').join('')+'</tr></thead><tbody>'+
    rows.map(row=>'<tr><th scope="row">'+row[0]+'</th>'+row.slice(1).map(cell=>'<td>'+cell+'</td>').join('')+'</tr>').join('')+'</tbody></table></div></section>').join('');
}
function defense() {
  return heading('Questions que le professeur peut poser','Répondez à voix haute avant d’ouvrir la réponse.','PRÉPARATION À LA SOUTENANCE')+
    ['Facile','Moyen','Avancé'].map(level=>'<section class="oral-section"><h2>'+level+'</h2>'+oral.filter(([name])=>name===level).map(([,q,a])=>'<details class="oral"><summary>'+q+icon('chevron-down')+'</summary><p>'+a+'</p></details>').join('')+'</section>').join('');
}
function printGuide() {
  const chapters=modules.map(([id,title,sub,,cards], index)=>
    '<section class="print-chapter"><h2>Module '+number(index)+' · '+title+'</h2><p>'+sub+'</p>'+
    cards.map((card,i)=>conceptCard(card,id,i,index).replace(/(<details class="concept" id="[^"]+") ?(?:open)?>/,'$1 open>').replace('<details class="teacher">','<details open class="teacher">')).join('')+'</section>').join('');
  return heading('Guide complet imprimable','Les huit modules, les comparatifs et les questions de soutenance dans une seule vue.')+
    '<button type="button" class="primary print-action" id="print-guide">'+icon('printer')+' Imprimer le guide</button>'+
    chapters+pipeline()+defense().replaceAll('<details class="oral">','<details open class="oral">')+sources();
}
function sources() {
  return heading('Références','Documentation officielle et fichiers qui attestent de la configuration du projet.')+
    '<section class="source-list"><h2>Documentation officielle</h2>'+references.map(([label,url])=>'<a href="'+url+'">'+label+icon('arrow-up-right')+'</a>').join('')+
    '</section><section class="source-list"><h2>Preuves dans le dépôt</h2>'+[
      ['Workflow GitHub Actions','../.github/workflows/quality.yml'],['Tests backend','../backend/tests/'],['Configuration Ruff et couverture','../backend/pyproject.toml'],
      ['Docker Compose','../compose.yaml'],['Protocole qualité','../docs/quality.md'],['Jalons vérifiés','../PLAN.md'],['Rapport RAGAS','../data/evaluation/ragas.json'],
      ['Rapport k6','../data/evaluation/k6-compose.json'],['Rapport SonarQube','../data/evaluation/sonar.json'],['Couverture Python','../data/evaluation/coverage.xml']
    ].map(([label,path])=>'<a href="'+path+'">'+label+icon('arrow-up-right')+'</a>').join('')+
    '</section><section class="status-panel"><h2>Résultats disponibles</h2><p>15 tests Pytest, 73,81 % de couverture des lignes Python et 51,39 % des branches. SonarQube indique un Quality Gate OK et zéro constat ouvert. Le scénario navigateur a été vérifié sur ordinateur et mobile. k6 a réalisé 409 requêtes sans erreur HTTP sous Compose. RAGAS a évalué une question synthétique avec les quatre métriques.</p></section>';
}

function render() {
  let hash = location.hash.slice(1) || 'accueil';
  const page = hash.split('--')[0];
  const index=modules.findIndex(module=>module[0]===page);
  if (page!==current) {
    current=page;
    const pages={accueil:home,pipeline,soutenance:defense,
      quiz:()=>heading('Quiz final','20 questions. Le score et les explications s’affichent après validation.','PRÉPARATION À LA SOUTENANCE')+quizMarkup(quiz,'final'),
      references:sources,impression:printGuide};
    main.innerHTML=index>=0?modulePage(index):(pages[page]??home)();
    main.querySelectorAll('[data-icon]').forEach(el=>{el.innerHTML=icon(el.dataset.icon);});
    updateNavigation();
  }
  setMenu(false);
  if(hash.includes('--')){
    const anchor=document.getElementById(hash);
    if(anchor?.tagName==='DETAILS')anchor.open=true;
    anchor?.scrollIntoView();
  }else{window.scrollTo(0,0);main.focus({preventScroll:true});}
}
function showNotice(value) {
  clearTimeout(noticeTimer);
  notice.hidden=false;
  notice.textContent=value;
  noticeTimer=setTimeout(()=>{notice.hidden=true;},2400);
}
async function copyCode(button) {
  const code=button.closest('.codebox').querySelector('code');
  try{
    await navigator.clipboard.writeText(code.textContent);
  }catch{
    const selection=window.getSelection();
    const range=document.createRange();
    range.selectNodeContents(code);
    selection.removeAllRanges();
    selection.addRange(range);
    if(!document.execCommand('copy')) {
      showNotice('Commande sélectionnée. Utilisez Ctrl+C.');
      return;
    }
    selection.removeAllRanges();
  }
  showNotice('Commande copiée.');
}

main.addEventListener('click',event=>{
  const button=event.target.closest('button');
  if(!button)return;
  if(button.id==='print-guide')window.print();
  if(button.hasAttribute('data-copy'))void copyCode(button);
  if(button.id==='complete-button'){
    if(complete.has(current))complete.delete(current);else complete.add(current);
    save('complete',[...complete]);
    button.setAttribute('aria-pressed',String(complete.has(current)));
    button.innerHTML=icon('check')+' '+(complete.has(current)?'Module révisé':'Marquer comme révisé');
    updateNavigation();
  }
  if(button.dataset.flash){
    const state=flashStates.get(current)??{index:0,revealed:false};
    const len=modules.find(module=>module[0]===current)[4].length;
    if(button.dataset.flash==='flip')state.revealed=!state.revealed;
    else {state.index=(state.index+(button.dataset.flash==='next'?1:-1)+len)%len;state.revealed=false;}
    flashStates.set(current,state);
    document.querySelector('#flash-host').innerHTML=flashCard(current);
    document.querySelector('[data-flash="'+button.dataset.flash+'"]').focus();
  }
});
main.addEventListener('submit',event=>{
  const form=event.target;
  if(!form.dataset.quiz)return;
  event.preventDefault();
  const questions=form.dataset.quiz==='final'?quiz:quiz.filter(q=>modules[q[0]][0]===form.dataset.quiz);
  const values=new FormData(form);
  let score=0;
  form.querySelectorAll('fieldset').forEach((field,index)=>{
    const [, ,choices,answer,explanation]=questions[index];
    const correct=Number(values.get('q'+index))===answer;
    score+=Number(correct);
    field.dataset.correct=String(correct);
    const correction=field.querySelector('.correction');
    correction.hidden=false;
    correction.textContent=(correct?'Correct. ':'Réponse attendue : '+choices[answer]+'. ')+explanation;
  });
  form.querySelector('output').textContent=score+' / '+questions.length+' · '+Math.round(score/questions.length*100)+' %';
  form.querySelector('output').scrollIntoView({block:'nearest'});
});
main.addEventListener('reset',event=>{
  event.target.querySelectorAll('fieldset').forEach(field=>{delete field.dataset.correct;field.querySelector('.correction').hidden=true;});
  event.target.querySelector('output').textContent='';
});
function searchConcepts() {
  const query=normalize(search.value.trim());
  const hit=query?modules.flatMap(([id,title,,,cards])=>cards.map((card,index)=>({id:title,hash:target(id,index),card})))
    .filter(({id,card})=>query.split(/\s+/).every(word=>normalize(id+' '+card.join(' ')).includes(word))).slice(0,16):[];
  results.innerHTML=hit.length?hit.map(({id,hash,card})=>'<a href="#'+hash+'"><div><strong>'+card[0]+'</strong><small>'+id+'</small></div>'+icon('arrow-right')+'</a>').join(''):
    '<p>'+(query?'Aucun concept correspondant.':'Tapez un terme pour chercher dans les huit modules.')+'</p>';
}
function openSearch() {
  if(!dialog.open)dialog.showModal();
  searchConcepts();
  search.focus();
}
document.querySelector('#search-button').addEventListener('click',openSearch);
search.addEventListener('input',searchConcepts);
results.addEventListener('click',event=>{
  const link=event.target.closest('a');
  if(!link)return;
  dialog.close();
  if(link.hash===location.hash)render();
});
document.addEventListener('keydown',event=>{
  if(event.key==='/'&&!['INPUT','TEXTAREA','SELECT'].includes(document.activeElement.tagName)&&!dialog.open){
    event.preventDefault();
    openSearch();
  }
  if(event.key==='Escape'&&mobileMenu)setMenu(false);
});
document.querySelector('#menu').addEventListener('click',()=>setMenu(!mobileMenu));
narrowScreen.addEventListener('change',()=>setMenu(false));
navigation.addEventListener('click',event=>{
  if(mobileMenu&&event.target.closest('a'))setMenu(false);
});
document.querySelector('#theme-button').addEventListener('click',()=>setTheme(document.documentElement.dataset.theme==='light'?'dark':'light'));
document.querySelectorAll('[data-icon]').forEach(el=>{el.innerHTML=icon(el.dataset.icon);});
setTheme(load('theme','dark'));
window.addEventListener('hashchange',render);
render();
