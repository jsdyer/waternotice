import test from'node:test';import assert from'node:assert/strict';import{select,observations,csv}from'../web/model.mjs';
test('arbitrary new systems searchable beyond presets',()=>{assert.equal(select([{name:'New system',province:'MB',kind:'BWA',reason:'pressure'}],{query:'new',province:'MB'}).length,1)});
test('a missing later record never becomes a lifted or safe event',()=>{const a=observations('a',[{retrieved_at:'first',records:[{id:'a'}]},{retrieved_at:'second',records:[]}]);assert.equal(a[0].present,true);assert.equal(a[1].present,false);assert.match(a[1].label,/lifting not confirmed/)});
test('spreadsheet formula characters and quoted system names are escaped',()=>{assert.match(csv([{name:'=BAD("x")'}]),/\x27=BAD/)});
test('one lifted notice leaves a separate notice on the same supply searchable',()=>{
  const rows=[{province:'NL',name:'Rocky Harbour',supply:'Gull Pond',issued:'2026-08-11'},
              {province:'NL',name:'Rocky Harbour',supply:'Gull Pond',issued:'2026-10-26',lifted:'2026-11-20'}];
  assert.deepEqual(select(rows,{query:'gull rocky'}),rows);
  assert.deepEqual(select(rows,{state:'listed'}),[rows[0]]);
  assert.deepEqual(select(rows,{state:'lifted',query:'2026-11'}),[rows[1]]);
  assert.match(csv(rows),/2026-11-20/);
});

test('New Brunswick end years and Do Not Drink orders remain distinguishable',()=>{
 const rows=[{province:'NB',kind:'DND',name:'Park',issued:'2022-03-03',lifted:'2022-03-10'},
             {province:'NB',kind:'NB order',name:'Park',issued:'2024-03-31',lifted:'2025'}];
 assert.deepEqual(select(rows,{province:'NB',query:'DND',state:'lifted'}),[rows[0]]);
 assert.deepEqual(select(rows,{query:'2025',state:'lifted'}),[rows[1]]);
 assert.deepEqual(select(rows,{state:'listed'}),[]);
});
