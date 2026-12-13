const screenImage=document.querySelector('#screen');
const choices=document.querySelectorAll('button[data-img]');
for(const button of choices)button.onclick=()=>{
  for(const item of choices)item.setAttribute('aria-pressed',String(item===button));
  screenImage.src=button.dataset.img+'.jpg';
  screenImage.alt='Jarvis Cinema '+button.dataset.img+' preview';
};
const repo='xvineet888-bit/Jarvis-Cinema';
const tag='v4.1.0-rc2';
const file='Jarvis-Cinema-Setup.exe';
const url='https://github.com/'+repo+'/releases/download/'+tag+'/'+file;
fetch('https://api.github.com/repos/'+repo+'/releases/tags/'+tag,{credentials:'omit'})
.then(r=>r.ok?r.json():null).then(data=>{
 if(data?.assets?.some(a=>a.browser_download_url===url && a.state==='uploaded')){
   const link=document.querySelector('#download');
   link.href=url;
   link.textContent='Download for Windows ↓';
 }
}).catch(()=>{});
