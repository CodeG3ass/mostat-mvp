import {computed} from 'vue';
export default {
 props:['rows','bars'],
 setup(props){
  const groups=computed(()=>{
   const result=new Map();
   for(const row of props.rows){const key=row.category+' · '+row.unit;if(!result.has(key))result.set(key,[]);result.get(key).push(row);}
   return [...result.entries()].map(([name,rows],i)=>({name,rows:rows.sort((a,b)=>a.period.localeCompare(b.period)),color:['#23796b','#ce8246','#5476b5','#a1669c','#9c941f','#b64d60'][i%6]}));
  });
  const periods=computed(()=>[...new Set(props.rows.map(r=>r.period))].sort());
  const maximum=computed(()=>Math.max(...props.rows.map(r=>r.value),1)*1.1);
  const x=p=>50+periods.value.indexOf(p)*620/Math.max(periods.value.length-1,1);
  const y=v=>225-v/maximum.value*195;
  const points=rows=>rows.map(r=>`${x(r.period)},${y(r.value)}`).join(' ');
  return {groups,periods,maximum,x,y,points,format:v=>new Intl.NumberFormat('ru-RU',{maximumFractionDigits:2}).format(v)};
 },
 template:`<div v-if="!rows.length" class="empty">Нет данных для выбранных фильтров</div>
 <div v-else-if="bars" class="bars"><div v-for="row in [...rows].sort((a,b)=>b.value-a.value)" :key="row.id" class="bar-row"><span>{{row.category}}</span><div class="bar-track"><div :style="{width:(row.value/maximum*100)+'%'}"></div></div><b>{{format(row.value)}} {{row.unit}}</b></div></div>
 <div v-else><svg viewBox="0 0 720 265" role="img" aria-label="Динамика показателя"><g v-for="tick in [0,.25,.5,.75,1]" :key="tick"><line x1="50" x2="670" :y1="y(maximum*tick)" :y2="y(maximum*tick)" stroke="#e1e8e4"/><text x="45" :y="y(maximum*tick)+4" text-anchor="end">{{format(maximum*tick)}}</text></g><g v-for="group in groups" :key="group.name"><polyline :points="points(group.rows)" fill="none" :stroke="group.color" stroke-width="2.5"/><circle v-for="r in group.rows" :key="r.id" :cx="x(r.period)" :cy="y(r.value)" r="4" :fill="group.color"><title>{{r.period}} · {{r.category}}: {{format(r.value)}} {{r.unit}}</title></circle></g><text v-for="(p,i) in periods" v-show="i===0||i===periods.length-1||periods.length<10" :key="p" :x="x(p)" y="250" text-anchor="middle">{{p}}</text></svg><div class="legend"><span v-for="g in groups" :key="g.name"><i :style="{background:g.color}"></i>{{g.name}}</span></div></div>`
};
