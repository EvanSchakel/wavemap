import {build} from 'esbuild'
import {readFileSync as read, writeFileSync} from 'node:fs'
import {fileURLToPath} from 'node:url'
process.chdir(fileURLToPath(new URL('.',import.meta.url)))
const get = name => JSON.parse(read('../data/'+name+'.json','utf8'))
const ids=[0,1,2]
const args=[get('model'),get('metrics'),ids.map(i=>read('../data/field'+i+'.zlib').toString('base64')),ids.map(i=>get('curve'+i))]
const result=await build({absWorkingDir:process.cwd(),entryPoints:['app.js'],write:false,bundle:true,minify:true})
const html=read('base.html','utf8').replace('/*bundle*/',()=>result.outputFiles[0].text).replace('/*data*/',()=>args.map(x=>JSON.stringify(x)).join(','))
writeFileSync('WaveMap.html',html)
