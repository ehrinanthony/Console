-- Compact response curves for the two Custom bus EQ options.
local M={}
-- The seven-band JSFX uses biquads. Prewarp the frequencies before
-- evaluating the corresponding analog magnitude, including both pass stages.
local kinds={[0]=2,[1]=0,[2]=5,[3]=1,[4]=4,[5]=3}
local function seven(R,t,f,previous,read)
 local rate=R.GetSetProjectInfo and R.GetSetProjectInfo(0,'PROJECT_SRATE',0,false) or 0
 if rate<=0 and R.GetAudioDeviceInfo then
  local ok,value=R.GetAudioDeviceInfo('SRATE')
  rate=ok and tonumber(value) or 0
 end
 if rate<=0 then rate=48000 end
 local values={'seven',rate}
 for i=0,35 do values[i+3]=read and read(i) or R.TrackFX_GetParam(t,f,i)end
 local signature=table.concat(values,'|')
 if previous and previous.signature==signature then return previous end
 local bands={signature=signature,rate=rate,trim=values[38]}
 for j=3,33,5 do
  if values[j+4]>.5 then
   local hz=values[j]
   local kind=kinds[math.floor(values[j+3]+.5)]
   bands[#bands+1]={index=(j-3)//5+1,hz=hz,kind=kind,g=values[j+1],width=1/math.max(.2,values[j+2]),
    warped=math.tan(math.pi*math.min(hz,.45*rate)/rate)}
  end
 end
 return bands
end
function M.read(R,t,f,previous,editor)
 if editor=='seven' then return seven(R,t,f,previous)end
 local bands,signature={},{}
 local function parameter(i)
  local ok,s=R.TrackFX_GetFormattedParamValue(t,f,i)
  if not ok then return end
  s=s:lower():gsub(',','.')
  local v=tonumber(s:match('[+-]?%d+%.?%d*'))
  if v then return s:find('khz',1,true) and v*1000 or v end
 end
 for i=0,R.TrackFX_GetNumParams(t,f)-3,3 do
  local ok,k,index,p=R.TrackFX_GetEQParam(t,f,i)
  if not ok or k<0 or p~=0 then break end
  if R.TrackFX_GetEQBandEnabled(t,f,k,index) then
   local hz,g,bw=parameter(i),parameter(i+1),parameter(i+2)
   if hz and hz>0 then
    local w=2^((bw or 1)/2)
    bands[#bands+1]={kind=k,hz=hz,g=g or 0,width=math.max(.001,w-1/w)}
    signature[#signature+1]=table.concat({k,hz,g or 0,w},',')
   end
  end
 end
 bands.signature=table.concat(signature,'|')
 if previous and previous.signature==bands.signature then return previous end
 return bands
end
-- Analog magnitude approximation with octave bandwidth. Parallel passes
-- share a sum, while normal sections contribute in series.
function M.response(bands,hz)
 local db,parallel=bands.trim or 0,nil
 local warped=bands.rate and math.tan(math.pi*math.min(hz,.499999*bands.rate)/bands.rate)
 for _,b in ipairs(bands)do
  local k,g=b.kind,b.g
  local r=warped and warped/b.warped or hz/b.hz
  local delta=(r-1/r)^2
  local width=b.width^2
  local a=10^(g/40)
  local num,den=1,1
  if k==2 then num,den=delta+width*a*a,delta+width/(a*a)
  elseif k==1 or k==4 then
   local x=k==1 and r*r or 1/(r*r)
   num,den=a*a*((a-x)^2+a*x*width),(1-a*x)^2+a*x*width
  elseif k==0 or k==5 then num,den=k==0 and r*r or 1/(r*r),delta+width
  elseif k==3 then num,den=delta,delta+width
  elseif k==6 then num,den=width*a^4,delta+width
  elseif k==7 then parallel=(parallel or 0)+a*a*math.sqrt(width/(delta+width)) end
  local stages=warped and (k==0 or k==5) and 2 or 1
  db=db+stages*10*math.log(math.max(1e-12,num/den),10)
 end
 return db+20*math.log(parallel or 1,10)
end
-- Read through the strip cache so edits on any band invalidate the thumbnail.
function M.thumbnail(R,read,selected,x,y,rect,line,text,disc)
 local bands=seven(R,nil,nil,nil,read)
 local left,mid,width=x+5,y+33,150
 local grid={53,62,68}
 local function px(hz)return left+width*math.log(hz/20,1000)end
 local function py(hz)return mid-math.max(-27,math.min(27,2*M.response(bands,hz)))end
 rect(x,y,160,78,{16,20,23})
 for j=-2,2 do rect(left,mid+12*j,width,1,j==0 and {83,94,99} or grid)end
 for _,hz in ipairs({100,1000,10000})do
  local u=px(hz)
  rect(u,y+5,1,56,grid)
  text(hz>=1000 and hz//1000 ..'k' or '100',u,y+69,22,9,{185,193,198})
 end
 local prev=py(20)
 local ink={104,218,198}
 for i=1,width do
  local v=py(20*1000^(i/width))
  line(left+i-1,prev,left+i,v,ink)
  prev=v
 end
 local chosen
 for _,b in ipairs(bands)do
  if b.index==selected then chosen=b
  else disc(px(b.hz),py(b.hz),2.6,{178,132,218})end
 end
 if chosen then disc(px(chosen.hz),py(chosen.hz),3.2,{255,219,58})end
end
function M.draw(bands,on,rect,line,text,tall,disc)
 local width=152
 local extra=tall and 100 or 0
 local center,range=56+extra/2,25+extra/2
 rect(4,24,width+4,75+extra,{16,20,23})
 local grid={57,66,68}
 for _,y in ipairs(tall and {31,68.5,106,143.5,181} or {31,56,81})do rect(6,y,width,1,grid)end
 for _,hz in ipairs({20,100,1000,10000,20000})do
  local x=6+width*math.log(hz/20,1000)
  rect(x,26,1,59+extra,grid)
  if hz<20000 then text(hz>=1000 and hz//1000 ..'k' or hz,math.max(15,x),92+extra,24,9)end
 end
 local key=tall and "tallPoints" or "points"
 local points=bands[key]
 if not points then
  points={}
  for i=0,width do
   local db=M.response(bands,20*1000^(i/width))
   points[i]=center-math.max(-range-5,math.min(range+5,db*range/12))
  end
  bands[key]=points
 end
 local ink=on and (bands.rate and {104,218,198} or {253,193,94}) or {128,134,135}
 for i=1,width do line(i+5,points[i-1],i+6,points[i],ink)end
 if bands.rate then
  local purple=on and {178,132,218} or ink
  for _,b in ipairs(bands)do
   local x=width*math.log(b.hz/20,1000)
   local y=points[math.max(0,math.min(width,math.floor(x+.5)))]
   disc(6+x,y,tall and 3.4 or 2.7,purple)
  end
 end
end
return M
