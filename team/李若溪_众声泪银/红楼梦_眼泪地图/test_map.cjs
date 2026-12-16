const assert=require('node:assert/strict');
const fs=require('node:fs'), path=require('node:path'), vm=require('node:vm');
const html=fs.readFileSync(path.join(__dirname,'眼泪地图.html'),'utf8');
const data=html.match(/id="dataset">(.*?)<\/script>/s)[1];
const script=html.match(/<script>\s*('use strict';.*)<\/script>/s)[1];
class Element {
 constructor(tag){this.tag=tag;this.children=[];this.attrs={};this.value='';this.textContent='';this.listeners={};}
 append(...args){this.children.push(...args)}
 get childElementCount(){return this.children.length}
 addEventListener(kind,fn){this.listeners[kind]=fn}
 setAttribute(k,v){this.attrs[k]=v}
 replaceChildren(){this.children=[]}
 invoke(kind){this.listeners[kind]()}
}
const els={};const get=id=>els[id]??(els[id]=new Element(id));get('dataset').textContent=data;
vm.runInNewContext(script,{document:{getElementById:get,createElement:x=>new Element(x)},Option:class{constructor(text,value){Object.assign(this,{text,value})}}});
const {events,stats}=JSON.parse(data);
assert.equal(events.length,stats.人物事件数);assert.equal(get('list').children.length,events.length);
const nodes=get('map').children.flatMap(region=>region.children[1].children);
const xiaoxiang=nodes.find(b=>b.textContent==='潇湘馆');assert.ok(xiaoxiang);
xiaoxiang.invoke('click');assert.equal(xiaoxiang.attrs['aria-pressed'],'true');assert.equal(get('resultTitle').textContent,'潇湘馆');
const located=events.filter(e=>e.示意节点==='潇湘馆');assert.equal(get('list').children.length,located.length);
get('person').value='林黛玉';get('person').invoke('change');assert.equal(get('list').children.length,located.filter(e=>e.人物==='林黛玉').length);
get('chapter').value='29';get('chapter').invoke('change');assert.equal(get('list').children.length,1);assert.equal(get('list').children[0].tag,'details');
get('extra').children[1].invoke('click');assert.equal(get('list').children.length,events.filter(e=>e.章回===29&&e.人物==='林黛玉'&&!e.示意节点).length);
get('chapter').value='30';get('chapter').invoke('change');assert.match(get('list').children[0].textContent,/没有记录/);
get('clear').invoke('click');assert.equal(get('list').children.length,events.length);assert.equal(get('extra').children[0].attrs['aria-pressed'],'true');
console.log('Map data and event handlers passed: render, place, person/chapter filters, empty state, reset');
