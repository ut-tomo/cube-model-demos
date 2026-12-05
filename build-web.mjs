import fs from 'node:fs';
for(const kind of ['deepcubea','alphacube']){fs.mkdirSync(`docs/${kind}`,{recursive:true});fs.copyFileSync('docs/index.html',`docs/${kind}/index.html`);}
fs.writeFileSync('docs/.nojekyll','');
