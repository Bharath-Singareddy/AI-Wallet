const fs=require('fs'),vm=require('vm'),assert=require('assert');
const src=fs.readFileSync('static/app.js','utf8').split('(async()=>{try{')[0];
const fake=()=>({classList:{toggle(){},remove(){}},addEventListener(){},innerHTML:'',textContent:'',style:{}});
const nodes={};const context=vm.createContext({console,Intl,Date,Math,crypto:require('crypto').webcrypto,document:{querySelector(s){return nodes[s]??=fake()},addEventListener(){},body:fake()},window:{},setTimeout,clearTimeout,URL,Blob,confirm:()=>true,FileReader:class{readAsDataURL(f){this.result='data:image/png;base64,AAAA';this.onload();}}});
vm.runInContext(src,context);
vm.runInContext(`
state.mode='real';state.real=fresh();month='2026-12';
state.real.transactions=[{id:'1',merchant:'Grocer',category:'Groceries',total:5000,date:'2026-12-01',items:[]},{id:'2',merchant:'Cafe',category:'Food & dining',total:2500,date:'2026-12-04',items:[]},{id:'3',merchant:'Grocer',category:'Groceries',total:10000,date:'2026-11-01',items:[]}];
state.real.budgets[month]=12000;
if(spend()!==7500||budget()-spend()!==4500||rate()!==-25||group()[0].value!==5000)throw Error('Incorrect spending calculation');
for(const name of Object.keys(pages)){page=name;if(!pages[name]().includes('heading'))throw Error('Page render failed: '+name)}
state.real.transactions.push({id:'4',merchant:'Fuel',category:'Transport',total:1234,date:'2026-12-08',items:[]});
if(spend()!==8734||budget()-spend()!==3266)throw Error('New expense failed to recalculate');
if(pct(100,0)!==null)throw Error('Zero previous month must be undefined');
const history=priceRecords({currency:'USD',transactions:[
{merchant:'A',date:'2026-12-01',currency:'USD',items:[{name:' Rice 5 lb ',price:1299},{name:'Milk',price:null}]},
{merchant:'B',date:'2026-12-02',currency:'USD',items:[{name:'rice 5 lb',price:1099},{name:'Rice 10 lb',price:1999}]},
{merchant:'Foreign',date:'2026-12-02',currency:'CAD',items:[{name:'Rice 5 lb',price:100}]}
]});
const rice=history.find(x=>x.key==='rice 5 lb');
if(history.length!==2||rice.records.length!==2||Math.min(...rice.records.map(x=>x.price))!==1099)throw Error('Price history normalization or currency separation failed');
page='receipt';
loadBatch([{name:'first.png',type:'image/png',size:200},{name:'second.png',type:'image/png',size:300}]);
if(receiptFileName!=='first.png'||receiptQueue.length!==1||receiptBatchTotal!==2)throw Error('Batch queue did not load');
loadNextReceipt();
if(receiptFileName!=='second.png'||receiptQueue.length!==0||receiptText!=='')throw Error('Batch did not advance to next receipt');
resetBatch();if(receiptImage||receiptQueue.length||receiptBatchTotal!==0)throw Error('Batch clear failed');


`,context);
console.log('PASS: monthly totals, budget remaining, comparison, categorization, all page templates, new expense recalculation, price history currency separation, and batch queue.');
