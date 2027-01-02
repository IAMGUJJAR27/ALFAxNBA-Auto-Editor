const cors={ "Access-Control-Allow-Origin":"*", "Access-Control-Allow-Methods":"POST,GET,OPTIONS", "Access-Control-Allow-Headers":"Content-Type,Authorization" };
const json=(data,status=200)=>new Response(JSON.stringify(data),{status,headers:{...cors,"Content-Type":"application/json"}});
export default {
 async fetch(req,env){
  const url=new URL(req.url);
  if(req.method==="OPTIONS")return new Response(null,{headers:cors});
  if(url.pathname==="/submit"&&req.method==="POST"){
   const uploadKey=(req.headers.get("Authorization")||"").replace(/^Bearer /,"");
   if(!env.STUDIO_UPLOAD_KEY||uploadKey!==env.STUDIO_UPLOAD_KEY)return json({error:"Unauthorized upload key"},401);
   try{
    const form=await req.formData(),script=String(form.get("script")||"").trim(),title=String(form.get("title")||"NBA Documentary").slice(0,100),editingPlan=String(form.get("editing_plan")||"").trim();
    if(editingPlan){let p;try{p=JSON.parse(editingPlan)}catch{return json({error:"Editing plan must be valid JSON"},400)}if(!p||!Array.isArray(p.scenes)||p.scenes.length>30)return json({error:"Editing plan needs a scenes array (maximum 30)"},400)}
    if(!script)return json({error:"Script is required"},400);
    const id=crypto.randomUUID(),prefix="jobs/"+id+"/",assetRows=[];
    let totalBytes=0;
    const files=form.getAll("assets").filter(x=>x&&typeof x.arrayBuffer==="function");
    if(files.length>16)return json({error:"Maximum 16 assets per project"},400);
    for(let i=0;i<files.length;i++){
     const file=files[i],name=(file.name||("asset-"+i)).replace(/[^a-zA-Z0-9._-]/g,"_");
     totalBytes+=file.size;if(totalBytes>7*1024*1024)return json({error:"Total assets must stay under 7 MB"},413);
     if(file.size>3*1024*1024) return json({error:"Each asset must be under 3 MB for this first upload build: "+name},413);
     const key=prefix+"assets/"+String(i).padStart(2,"0")+"-"+name;
     await env.JOBS.put(key,file.stream(),{httpMetadata:{contentType:file.type||"application/octet-stream"}});
     assetRows.push({key,name,type:file.type,size:file.size});
    }
    await env.JOBS.put(prefix+"manifest.json",JSON.stringify({id,title,script,editing_plan:editingPlan,assets:assetRows,created_at:new Date().toISOString()}),{httpMetadata:{contentType:"application/json"}});
    const dispatch=await fetch("https://api.github.com/repos/"+env.GITHUB_REPO+"/actions/workflows/"+env.GITHUB_WORKFLOW+"/dispatches",{method:"POST",headers:{"Authorization":"Bearer "+env.GITHUB_TOKEN,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28","Content-Type":"application/json","User-Agent":"ALFAxNBA-Upload-Studio"},body:JSON.stringify({ref:"feature/stage-1-smoke-render",inputs:{job_id:id}})});
    if(!dispatch.ok){const detail=await dispatch.text();return json({error:"GitHub dispatch failed: "+detail.slice(0,400)},502)}
    return json({ok:true,job_id:id,assets:assetRows.length});
   }catch(e){return json({error:e.message||"Upload failed"},500)}
  }
  if(url.pathname.startsWith("/job/")&&req.method==="GET"){
   const token=(req.headers.get("Authorization")||"").replace(/^Bearer /,"");
   if(!env.UPLOAD_GATE_TOKEN||token!==env.UPLOAD_GATE_TOKEN)return json({error:"Unauthorized"},401);
   const id=url.pathname.split("/").pop();if(!/^[0-9a-f-]{36}$/i.test(id))return json({error:"Invalid job id"},400);
   const obj=await env.JOBS.get("jobs/"+id+"/manifest.json");if(!obj)return json({error:"Job not found"},404);
   const manifest=await obj.json(),assets=[];
   for(const a of manifest.assets){const item=await env.JOBS.get(a.key);if(!item)throw new Error("Missing asset "+a.name);assets.push({name:a.name,type:a.type,data:Array.from(new Uint8Array(await item.arrayBuffer()))})}
   return json({manifest,assets});
  }
  return json({service:"ALFAxNBA upload worker",ready:true});
 }
};