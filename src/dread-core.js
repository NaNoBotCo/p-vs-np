/* Deterministic, bounded toys. Not encryption, not evidence for P vs NP. */
(function(root,factory){var api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.DreadCore=api;})(typeof globalThis!=='undefined'?globalThis:this,function(){
'use strict';
function seal(code,salt){if(!Number.isInteger(code)||code<0||code>9999)throw Error('code range');return (code*7919+salt)%10000;}
function search(target,salt){var start=0;for(var i=0;i<10000;i++){start++;if(seal(i,salt)===target)return {code:i,attempts:start};}return {code:null,attempts:start};}
function generate(n){if(!Number.isInteger(n)||n<1||n>100000)throw Error('line range');var a=new Float64Array(n+1);for(var i=1;i<=n;i++)a[i]=a[i-1]+i;return a;}
function check(a,mode){if(!a||a.length<2||a[0]!==0)return {ok:false,checked:0};for(var i=1;i<a.length;i++){var expected=mode==='formula'?i*(i+1)/2:a[i-1]+i;if(a[i]!==expected)return {ok:false,checked:i};}return {ok:true,checked:a.length-1};}
function dayGap(a,b){return Math.round((Date.parse(b)-Date.parse(a))/86400000);}
return {seal:seal,search:search,generate:generate,check:check,dayGap:dayGap};
});
