// Orthographic local model viewer, drawing the same pieces as the HIP study.
(()=>{
const $=id=>document.getElementById(id);
const canvas=$('modelView');
const gl=canvas.getContext('webgl2',{antialias:true,alpha:true});
if(!gl||typeof timberParts==="undefined"){
    $('interactive').hidden=true;
    $('fallback').hidden=false;
    return;
}
const vs=`#version 300 es
layout(location=0) in vec3 local;
layout(location=1) in float lightLoss;
out float shadeFactor;
uniform vec3 rightV,upV,frontV;
uniform vec2 center,scale;
uniform vec3 lift;
out vec3 pos;
void main(){
  pos=local;
  shadeFactor=1.-lightLoss;
  vec3 p=pos+lift;
  vec2 uv=vec2(dot(p,rightV),dot(p,upV));
  gl_Position=vec4((uv-center)*scale,-dot(p,frontV)/700.,1.);
}`;
const fs=`#version 300 es
precision highp float;
in vec3 pos;
in float shadeFactor;
uniform vec3 color,grain,frontV;
out vec4 frag;
float hash2(vec2 xy){
  vec3 s=fract(xy.xyx*vec3(.1031,.1030,.0973));
  s+=dot(s,s.yzx+33.33);
  return fract((s.x+s.y)*s.z);
}
float knots(vec2 st){
  vec2 i=floor(st),f=fract(st);f=f*f*(3.-2.*f);
  return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),
             mix(hash2(i+vec2(0,1)),hash2(i+1.),f.x),f.y);
}
void main(){
  vec3 n=normalize(cross(dFdx(pos),dFdy(pos)));
  vec3 light=normalize(vec3(.63,1.,.42));
  vec3 c=pos-grain*dot(pos,grain);
  float along=dot(pos,grain);
  float across=dot(c,vec3(.68,.88,-.77));
  vec2 uv=vec2(along*.15,across*2.14);
  uv.y+=.43*knots(uv*.4)+.22*sin(.43*along);
  float colorVar=.67+.40*knots(uv)+.26*knots(uv*vec2(2.6,5.3));
  float endGrain=abs(dot(n,grain));
  float rings=sin(length(c)*3.4+.86*knots(uv*.47))*.055;
  float shade=.243+.83*max(dot(n,light),0.)+.21*max(dot(n,frontV),0.)+.105*n.y;
  vec3 rgb=color*shade*vec3(1.95,2.29,2.45)*(colorVar+rings-endGrain*.072);
  rgb+=vec3(.12,.087,.065)*pow(max(dot(normalize(light+frontV),n),0.),18.);
  rgb+=.035*pow(1.-abs(dot(n,frontV)),3.);
  frag=vec4(pow(rgb*shadeFactor,vec3(.455)),1.);
}`;
const program=gl.createProgram();
for(const [type,text] of [[gl.VERTEX_SHADER,vs],[gl.FRAGMENT_SHADER,fs]]){
    const s=gl.createShader(type);
    gl.shaderSource(s,text);gl.compileShader(s);
    if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));
    gl.attachShader(program,s);
}
gl.linkProgram(program);
if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
gl.useProgram(program);gl.enable(gl.DEPTH_TEST);
const uniform=name=>gl.getUniformLocation(program,name);
const loc=Object.fromEntries('rightV upV frontV center scale lift color grain'.split(' ').map(k=>[k,uniform(k)]));
function buffer(data,type){
    const b=gl.createBuffer();
    gl.bindBuffer(type,b);gl.bufferData(type,data,gl.STATIC_DRAW);
}
function decode(base64,Ctor){return new Ctor(Uint8Array.from(atob(base64),c=>c.charCodeAt(0)).buffer)}
function load(part){
    if(part.vao)return;
    part.vao=gl.createVertexArray();
    gl.bindVertexArray(part.vao);
    part.points=decode(part.v,Float32Array);
    const tris=decode(part.t,Uint16Array);
    part.count=tris.length;
    buffer(part.points,gl.ARRAY_BUFFER);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0,3,gl.FLOAT,false,0,0);
    if(part.occlusion){
        const loss=decode(part.occlusion,Uint8Array).map(v=>255-v);
        buffer(loss,gl.ARRAY_BUFFER);
        gl.enableVertexAttribArray(1);
        gl.vertexAttribPointer(1,1,gl.UNSIGNED_BYTE,true,0,0);
    }
    buffer(tris,gl.ELEMENT_ARRAY_BUFFER);
}
let pieces=[],az=-.6,el=.42,zoom=1,shift=[0,0];
const assembly=$('assembly'),member=$('member'),space=$('space');
const framing={
    36:[.80,.45,16,118,'前后两个小斗托住同一根梁。梁头下口与横栱的上口相合，外端的半银锭榫接住交互斗。拖动模型仰看切口。'],
    37:[-.80,.89,21,46,'两根挑檐槫在替木上方接长。合拢后沿圆面找接缝，拆开后可以对照榫头和卯口。'],
    39:[2.12,.26,9,78,'正面四跳向殿内逐层伸出。最上一跳和柱心的两枚垫木共同托住四椽明栿。'],
    40:[-.97,.28,8,82,'三跳后保持在同一位置叠托，上面用短栱托起天花边框。'],
    41:[-1.93,.34,9,87,'一只栌斗开三向槽。斜华栱沿角线挑出，顶上两根短翼栱交接。'],
    42:[2.33,.32,8,61,'这朵从两根柱之间的枋上起跳。合拢后看三层华栱如何把天花托到同一高度。'],
    43:[.92,.39,28,178,'三根丁栿嵌入两榀草架，短柱上架太平梁和叉手。旋转到上方能看到成对的搭口。'],
    44:[.95,.35,20,155,'丁栿上立短柱，连接门系头栿。正中的驼峰和替木托住外伸的脊槫。'],
    38:[1.07,.31,14,124,'短柱两头都有榫。下端穿入驼峰，上端进入斗底。切换单件再仰看，可以看见斗底的卯眼。'],
    29:[1.16,.49,18,39,'沿栱身滑开交互斗。仰看斗底内侧的开口，再把间距拉回零。'],
    30:[-.61,1.01,33,46,'从上方看榫颈和放宽的榫头。正视会被另一根枋遮挡，转到背面能看卯口。'],
    31:[1.14,.51,18,48,'叉手根插入平梁，旁边的楔子占住外侧斜口。切到全件，可以看脊下两根叉手相交。'],
    32:[-.72,.31,14,77,'阑额等厚插进柱头，两侧直卯保留中间柱芯。两端只展示靠近柱头的一段。'],
    33:[-2.38,.39,20,75,'转角的两根阑额沿相邻墙身退出。柱头上方的圆榫留给栌斗。'],
    34:[1.12,.55,17,43,'每架四椽栿上用四个暗楔接住缴背。切到全件看四处位置，再放大看两侧的孔。'],
    35:[1.24,.34,12,103,'驼峰底下用两枚暗楔，顶部有一枚连向栌斗。仰看驼峰，可以看到底面的两处卯眼。']
};
let detail=null,closeup=false;
function frameButton(){
    if(!$('extent'))return;
    $('extent').textContent=closeup?'看全件':'看接头';
    $('extent').setAttribute('aria-pressed',String(closeup));
}
const clamp=(x,l,h)=>Math.max(l,Math.min(h,x));
function paint(){
    const dpr=Math.min(devicePixelRatio,2);
    const w=Math.round(canvas.clientWidth*dpr),h=Math.round(canvas.clientHeight*dpr);
    if(w*h===0)return;
    if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}
    gl.viewport(0,0,w,h);
    gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
    const a=Math.sin(az),b=Math.cos(az),u=Math.sin(el),v=Math.cos(el);
    const list=member.value==='all'?pieces:[pieces[+member.value]];
    const step=+space.value;
    let x0=Infinity,x1=-Infinity,y0=Infinity,y1=-Infinity;
    for(const part of list){
        const pts=part.points;
        for(let i=0;i<pts.length;i+=3){
            const X=pts[i]+step*part.motion[0],Z=pts[i+2]+step*part.motion[2];
            const x=X*b-Z*a;
            const y=(pts[i+1]+step*part.motion[1])*v-(X*a+Z*b)*u;
            x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y);
        }
    }
    if(closeup&&detail){
        // Project the contact location for every selected member. Keep
        // that joint centred when parts move on different axes.
        x0=y0=Infinity;x1=y1=-Infinity;
        for(const part of list){
            const [dx,dy,dz]=part.motion;
            const cx=(dx*b-dz*a)*step,cy=(dy*v-(dx*a+dz*b)*u)*step;
            const radius=detail[3]*.45;
            x0=Math.min(x0,cx-radius);x1=Math.max(x1,cx+radius);
            y0=Math.min(y0,cy-radius);y1=Math.max(y1,cy+radius);
        }
    }
    const k=1.76*zoom/Math.max((x1-x0)/w,(y1-y0)/h);
    gl.uniform3f(loc.rightV,b,0,-a);gl.uniform3f(loc.upV,-u*a,v,-u*b);
    gl.uniform3f(loc.frontV,a*v,u,b*v);
    gl.uniform2f(loc.scale,k/w,k/h);
    gl.uniform2f(loc.center,(x0+x1)*.5-shift[0]*dpr*2/k,(y0+y1)*.5+shift[1]*dpr*2/k);
    for(const part of list){
        gl.bindVertexArray(part.vao);
        gl.uniform3fv(loc.color,part.rgb);
        gl.uniform3fv(loc.grain,part.axis);
        gl.uniform3fv(loc.lift,part.motion.map(n=>n*step));
        gl.drawElements(gl.TRIANGLES,part.count,gl.UNSIGNED_SHORT,0);
    }
    $('amount').textContent=step+' 分';
    $('pieceCount').textContent=member.value==='all'?pieces.length+' 件':list[0].name;
    $('zoomLevel').textContent=Math.round(zoom*100)+'%';
    canvas.dataset.scene=assembly.value;
}
function fit(){zoom=1;shift=[0,0];frameButton();paint()}
if($('extent'))$('extent').onclick=()=>{closeup=!closeup;fit()};
function reset(){
    const k=+assembly.value.split('-')[1];
    if(detail){
        [az,el]=detail;
        closeup=member.value==='all'&&k<39&&![32,33,36,38].includes(k);
        fit();return;
    }
    az=k===27?-.95:k===25 ? .59 : k===28 ? .42 : -.55;
    el=k===27 ? .24 : k===22 ? .36 : .44;
    fit();
}
function show(){
    pieces=timberParts[assembly.value];
    member.replaceChildren(new Option('全部构件','all'));
    pieces.forEach((p,i)=>{
        if(!p.motion)p.motion=[0,p.y,0];
        load(p);
        member.add(new Option(String(i+1).padStart(2,'0')+'　'+p.name,i));
    });
    const k=+assembly.value.split('-')[1];
    detail=framing[k]||null;
    space.value=detail?detail[2]:({22:29,23:20,24:20,25:21,26:0,27:24,28:13})[k];
    $('focusNote').textContent=detail?detail[4]:({
        22:'三根栱在角柱上分层相交。转到斜后方，可以看到中间一根上下两面的缺口。',
        23:'斜栱和正向两栱落在第一跳端部的小斗上。合拢后从下方看承托。',
        24:assembly.value[0]==='0'?'两侧令栱伸至平盘斗，和斜出的耍头相交。':'顺着角昂向下看，两根横栱的底面随昂的坡度开槽。',
        25:'柱头保留上段。选择栌斗单件，向上翻看斗底的圆孔。',
        26:'两跳叠在一起看。中间小斗把上层栱的重量传给下层栱。',
        27:'先单看角草栿的底面，再看两层角昂和由昂尾端。三个孔的位置随斜率改变。',
        28:'小木栓各有一半埋进上下两件木料。单看散斗可以看到孔底。'
    })[k];
    member.value='all';
    space.disabled=false;
    reset();
}
function gap(step){space.value=step;paint()}
function size(f){zoom=clamp(zoom*f,.5,7);paint()}
assembly.onchange=show;
member.onchange=()=>{space.disabled=member.value!=='all';closeup=false;fit()};
space.oninput=paint;
$('closeFit').onclick=()=>{member.value='all';space.disabled=false;gap(0);fit()};
$('split').onclick=()=>{member.value='all';space.disabled=false;gap(detail?detail[2]:26);fit()};
$('home').onclick=reset;
$('plus').onclick=()=>size(1.22);
$('minus').onclick=()=>size(1/1.22);
$('under').onclick=()=>{el=-.97;fit()};
let drag;
canvas.onpointerdown=e=>{
    canvas.setPointerCapture(e.pointerId);
    drag=[e.clientX,e.clientY,e.shiftKey||e.button===2];
};
canvas.onpointermove=e=>{
    if(!drag)return;
    const dx=e.clientX-drag[0],dy=e.clientY-drag[1];
    if(drag[2]){shift[0]+=dx;shift[1]+=dy}
    else{az-=dx*.008;el=clamp(el+dy*.008,-1.56,1.56)}
    drag[0]=e.clientX;drag[1]=e.clientY;
    paint();
};
canvas.onpointerup=canvas.onpointercancel=canvas.onlostpointercapture=()=>{drag=null};
canvas.oncontextmenu=e=>e.preventDefault();
canvas.addEventListener('wheel',e=>{e.preventDefault();size(Math.exp(-e.deltaY*.001))},{passive:false});
canvas.onkeydown=e=>{
    if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','+','-','Home'].includes(e.key))return;
    e.preventDefault();
    if(e.key==='Home')return reset();
    if(e.key==='+'||e.key==='-')return size(e.key==='+'?1.22:1/1.22);
    az+=e.key==='ArrowLeft'?-.15:e.key==='ArrowRight' ? .15 : 0;
    el=clamp(el+(e.key==='ArrowUp' ? .15 : e.key==='ArrowDown'?-.15:0),-1.56,1.56);
    paint();
};
show();
new ResizeObserver(paint).observe(canvas);
})();
