import test from'node:test';import assert from'node:assert/strict';import{select,observations,csv}from'../web/model.mjs';
test('arbitrary new systems searchable beyond presets',()=>{assert.equal(select([{name:'New system',province:'MB',kind:'BWA',reason:'pressure'}],{query:'new',province:'MB'}).length,1)});
test('a missing later record never becomes a lifted or safe event',()=>{const a=observations('a',[{retrieved_at:'first',records:[{id:'a'}]},{retrieved_at:'second',records:[]}]);assert.equal(a[0].present,true);assert.equal(a[1].present,false);assert.match(a[1].label,/lifting not confirmed/)});
test('spreadsheet formula characters and quoted system names are escaped',()=>{assert.match(csv([{name:'=BAD("x")'}]),/\x27=BAD/)});
