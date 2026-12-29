package io.github.eloi699.clipfit;
import android.app.*;
import android.content.*;
import android.net.Uri;
import android.os.Bundle;
import androidx.core.content.FileProvider;
import java.io.*;

public class Check extends Instrumentation {
    public void onCreate(Bundle b){super.onCreate(b);start();}
    public void onStart(){
        Bundle report=new Bundle();
        try{
            Context ctx=getTargetContext();
            File dir=new File(ctx.getCacheDir(),"shared");dir.mkdirs();
            File f=new File(dir,"prueba.mp4");
            try(InputStream in=getContext().getAssets().open("clip.mp4"); OutputStream out=new FileOutputStream(f)){
                byte[] buf=new byte[65536];int n;while((n=in.read(buf))!=-1)out.write(buf,0,n);
            }
            Uri uri=FileProvider.getUriForFile(ctx,ctx.getPackageName()+".files",f);
            Intent i=new Intent(ctx,MainActivity.class).setAction(Intent.ACTION_SEND).setType("video/mp4")
                .putExtra(Intent.EXTRA_STREAM,uri).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_GRANT_READ_URI_PERMISSION);
            MainActivity a=(MainActivity)startActivitySync(i);
            for(int j=0;j<90&&a.src==null;j++){Thread.sleep(300);waitForIdleSync();}
            if(a.src==null)throw new IOException(a.state.getText().toString());
            runOnMainSync(()->{a.select(1);a.action.performClick();});
            for(int j=0;j<300&&a.working;j++){Thread.sleep(500);runOnMainSync(()->{});}
            if(a.result==null||a.temp==null||a.temp.length()!=1000000)throw new IOException(a.state.getText().toString());
            report.putString("result","PASS "+a.temp.getName()+" "+a.temp.length());
            runOnMainSync(()->a.save.performClick());
            for(int j=0;j<60&&a.copying;j++){Thread.sleep(250);runOnMainSync(()->{});}
            report.putString("save",a.save.getText().toString());
            finish(Activity.RESULT_OK,report);
        }catch(Throwable e){report.putString("failure",android.util.Log.getStackTraceString(e));finish(0,report);}
    }
}
