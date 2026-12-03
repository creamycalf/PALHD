package local.pal98.hd;
import android.app.Activity;
import android.os.Bundle;
import android.content.Intent;
import android.net.Uri;
import android.webkit.*;
import android.util.Base64;
import java.io.*;
import java.util.*;

public class MainActivity extends Activity {
 WebView web; ValueCallback<Uri[]> files; byte[] backup; boolean foreground=true;
 @Override public void onCreate(Bundle state){
  super.onCreate(state); boolean qa=getIntent().getBooleanExtra("qa",false);WebView.setWebContentsDebuggingEnabled(qa);web=new WebView(this); setContentView(web);
  web.getSettings().setJavaScriptEnabled(true);web.getSettings().setDomStorageEnabled(true);
  web.getSettings().setMediaPlaybackRequiresUserGesture(false);
  web.getSettings().setAllowFileAccess(false);web.getSettings().setAllowContentAccess(true);
  web.addJavascriptInterface(new Object(){@JavascriptInterface public void paused(){runOnUiThread(()->{if(!foreground){web.onPause();web.pauseTimers();}});}
   @JavascriptInterface public void save(String data){
   if(data.length()>16000000)return;backup=Base64.decode(data,Base64.DEFAULT);
   runOnUiThread(()->{Intent i=new Intent(Intent.ACTION_CREATE_DOCUMENT);i.setType("application/zip");i.addCategory(Intent.CATEGORY_OPENABLE);i.putExtra(Intent.EXTRA_TITLE,"pal98-saves.zip");startActivityForResult(i,2);});
  }},"PALAndroid");
  web.setWebChromeClient(new WebChromeClient(){
   @Override public boolean onShowFileChooser(WebView v,ValueCallback<Uri[]> cb,FileChooserParams p){if(files!=null)files.onReceiveValue(null);files=cb;Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT);i.addCategory(Intent.CATEGORY_OPENABLE);i.setType("*/*");i.putExtra(Intent.EXTRA_ALLOW_MULTIPLE,true);startActivityForResult(i,1);return true;}
  });
  web.setWebViewClient(new WebViewClient(){
   @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest r){return !"appassets.androidplatform.net".equals(r.getUrl().getHost());}
   @Override public WebResourceResponse shouldInterceptRequest(WebView v,WebResourceRequest r){
    Uri u=r.getUrl();String p=u.getPath();
    try{if(!"https".equals(u.getScheme())||!"appassets.androidplatform.net".equals(u.getHost())||p.contains(".."))throw new IOException();
     if(p.equals("/"))p="/index.html";
     String ext=p.substring(p.lastIndexOf('.')+1);String mime="application/octet-stream";
     switch(ext){case "html":mime="text/html";break;case "js":case "mjs":mime="text/javascript";break;case "css":mime="text/css";break;case "json":mime="application/json";break;case "wasm":mime="application/wasm";break;case "png":mime="image/png";break;case "ogg":mime="audio/ogg";break;case "ttf":mime="font/ttf";break;}
     return new WebResourceResponse(mime,null,200,"OK",Collections.singletonMap("Cache-Control","no-cache"),getAssets().open("www"+p));
    }catch(Exception e){return new WebResourceResponse("text/plain","UTF-8",404,"Not Found",Collections.emptyMap(),new ByteArrayInputStream(new byte[0]));}
   }
  });
  web.loadUrl("https://appassets.androidplatform.net/"+(qa?"?test=1":""));
 }
 @Override protected void onActivityResult(int req,int result,Intent data){super.onActivityResult(req,result,data);
  if(req==1&&files!=null){files.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(result,data));files=null;}
  if(req==2&&result==RESULT_OK&&data!=null&&backup!=null){try(OutputStream s=getContentResolver().openOutputStream(data.getData())){s.write(backup);}catch(Exception e){android.widget.Toast.makeText(this,"备份失败，请重试",1).show();}finally{backup=null;}}
 }
 @Override public void onBackPressed(){web.evaluateJavascript("window.palHostBack?.()",null);}
 @Override protected void onPause(){foreground=false;web.evaluateJavascript("Promise.resolve(window.palHostLifecycle?.(false)).finally(()=>PALAndroid.paused())",null);web.postDelayed(()->{if(!foreground){web.onPause();web.pauseTimers();}},1500);super.onPause();}
 @Override protected void onResume(){super.onResume();foreground=true;if(web!=null){web.resumeTimers();web.onResume();web.evaluateJavascript("window.palHostLifecycle?.(true)",null);}}
}
