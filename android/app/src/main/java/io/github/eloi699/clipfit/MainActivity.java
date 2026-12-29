package io.github.eloi699.clipfit;

import android.app.*;
import android.content.*;
import android.database.Cursor;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.media.MediaMetadataRetriever;
import android.net.Uri;
import android.os.*;
import android.provider.*;
import android.text.InputType;
import android.view.*;
import android.widget.*;
import androidx.core.content.FileProvider;
import androidx.media3.common.*;
import androidx.media3.effect.Presentation;
import androidx.media3.transformer.*;
import java.io.*;
import java.util.*;
import java.util.concurrent.*;

public final class MainActivity extends Activity {
    static final int BG=0xff10151f, CARD=0xff1d2837, TEXT=0xfff3f6fc, SUB=0xffb3c2d6, MINT=0xff78ebc6;
    final ExecutorService io=Executors.newSingleThreadExecutor();
    final Handler handler=new Handler(Looper.getMainLooper());
    final ArrayList<Button> chips=new ArrayList<>();
    LinearLayout page;
    TextView title, info, state;
    Button choose, action, save;
    ProgressBar progress;
    ImageView cover;
    SharedPreferences prefs;
    int mb, generation, tries, width, height, bitrate;
    long bytes, duration;
    boolean audio, working, copying;
    Uri src, result;
    String mime;
    File temp;
    Transformer encoder;

    int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
    GradientDrawable shape(int color,int r){
        GradientDrawable d=new GradientDrawable(); d.setColor(color);d.setCornerRadius(dp(r));return d;
    }
    void add(View v,int h,int top){
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,h<0?h:dp(h));
        lp.topMargin=dp(top);page.addView(v,lp);
    }
    TextView text(String value,int size,int color,int top,boolean bold){
        TextView t=new TextView(this);t.setText(value);t.setTextSize(size);t.setTextColor(color);
        if(bold)t.setTypeface(Typeface.DEFAULT_BOLD);
        add(t,-2,top);return t;
    }
    Button btn(String label,boolean primary,View.OnClickListener listener){
        Button b=new Button(this);b.setText(label);b.setAllCaps(false);b.setTextSize(15);
        b.setMinWidth(0);b.setMinimumWidth(0);b.setPadding(dp(4),0,dp(4),0);
        b.setTypeface(Typeface.DEFAULT_BOLD);b.setBackground(shape(primary?MINT:CARD,15));
        b.setTextColor(primary?BG:TEXT);b.setOnClickListener(listener);return b;
    }
    @Override public void onCreate(Bundle b){
        super.onCreate(b);
        prefs=getSharedPreferences("clipfit",MODE_PRIVATE);
        mb=prefs.getInt("mb",20);
        ScrollView root=new ScrollView(this);
        root.setBackgroundColor(BG);
        root.setOnApplyWindowInsetsListener((v,i)->{
            android.graphics.Insets in=i.getSystemWindowInsets();
            v.setPadding(in.left,in.top,in.right,in.bottom);return i;
        });
        page=new LinearLayout(this);page.setOrientation(LinearLayout.VERTICAL);
        page.setPadding(dp(22),dp(22),dp(22),dp(28));root.addView(page);setContentView(root);
        TextView logo=text("  ClipFit",22,MINT,0,true);
        logo.setCompoundDrawablesWithIntrinsicBounds(0,0,0,0);
        android.graphics.drawable.Drawable icon=getDrawable(R.drawable.icon);
        icon.setBounds(0,0,dp(34),dp(34));logo.setCompoundDrawables(icon,null,null,null);
        logo.setGravity(Gravity.CENTER_VERTICAL);
        title=text("Prepara tu vídeo",28,TEXT,26,true);
        title.setMaxLines(2);title.setEllipsize(android.text.TextUtils.TruncateAt.END);
        info=text("Elige un vídeo o compártelo desde tu galería con ClipFit.",16,SUB,8,false);
        cover=new ImageView(this);cover.setScaleType(ImageView.ScaleType.CENTER_CROP);
        cover.setBackground(shape(CARD,18));cover.setClipToOutline(true);add(cover,156,18);cover.setVisibility(View.GONE);
        choose=btn("Elegir vídeo",false,v->pick());add(choose,52,18);
        text("Tamaño de salida",17,TEXT,26,true);
        LinearLayout row=new LinearLayout(this);add(row,50,12);
        for(int size:new int[]{10,20,50,0}){
            Button c=btn(size==0?"Otro":size+" MB",false,v->{if(size==0)custom();else select(size);});
            c.setTextSize(13);LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,-1,1);
            if(size!=0)lp.rightMargin=dp(6);row.addView(c,lp);chips.add(c);
        }
        state=text("",15,SUB,18,false);
        progress=new ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal);
        progress.setMax(100);add(progress,8,12);progress.setVisibility(View.GONE);
        action=btn("Comprimir",true,v->{if(working)cancel();else if(result!=null)share();else start();});
        add(action,56,18);
        save=btn("Guardar en el dispositivo",false,v->saveVideo());add(save,50,10);
        TextView footer=text("Se procesa en tu móvil. El original se conserva.",13,SUB,20,false);
        footer.setGravity(Gravity.CENTER);
        reset();
        File dir=new File(getCacheDir(),"shared");dir.mkdirs();
        File[] old=dir.listFiles();if(old!=null)for(File f:old)if(System.currentTimeMillis()-f.lastModified()>86400000L)f.delete();
        Intent intent=getIntent();
        if(Intent.ACTION_SEND.equals(intent.getAction())){
            Object value=intent.getParcelableExtra(Intent.EXTRA_STREAM);
            if(value instanceof Uri)load((Uri)value);
        }
    }
    void reset(){
        result=null;save.setEnabled(true);save.setText("Guardar en el dispositivo");save.setVisibility(View.GONE);progress.setVisibility(View.GONE);
        action.setText("Comprimir a "+mb+" MB");action.setEnabled(src!=null);action.setAlpha(src==null?.48f:1f);
        state.setText(src==null?"El tamaño inicial es ajustable.":bytes>0&&bytes<=limit()?"Ya cabe. Puedes compartir el original.":"Se generará una copia MP4 de "+mb+" MB.");
        if(src!=null&&bytes>0&&bytes<=limit()){
            result=src;action.setText("Compartir original");
        }
        int index=mb==10?0:mb==20?1:mb==50?2:3;
        for(int i=0;i<4;i++){
            Button c=chips.get(i);if(i==3)c.setText(index==3?mb+" MB":"Otro…");
            c.setBackground(shape(i==index?MINT:CARD,13));c.setTextColor(i==index?BG:TEXT);
        }
    }
    long limit(){return mb*1000000L;}
    void select(int n){if(working||copying||n==mb)return;mb=n;prefs.edit().putInt("mb",n).apply();reset();}
    void custom(){
        EditText e=new EditText(this);e.setInputType(InputType.TYPE_CLASS_NUMBER);e.setText(""+mb);e.selectAll();
        AlertDialog dlg=new AlertDialog.Builder(this).setTitle("Tamaño en MB").setMessage("Elige entre 1 y 2000 MB.")
            .setView(e).setNegativeButton("Cancelar",null).setPositiveButton("Aplicar",null).show();
        dlg.getButton(-1).setOnClickListener(v->{try{int n=Integer.parseInt(e.getText().toString());
            if(n>=1&&n<=2000){select(n);dlg.dismiss();return;}}catch(NumberFormatException ignored){}
            e.setError("Usa un número entre 1 y 2000");});
    }
    void pick(){
        startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("video/*")
            .addCategory(Intent.CATEGORY_OPENABLE),21);
    }
    @Override protected void onActivityResult(int request,int code,Intent data){
        super.onActivityResult(request,code,data);
        if(request==21&&code==RESULT_OK&&data!=null)load(data.getData());
    }
    void load(Uri uri){
        if(uri==null||!"content".equals(uri.getScheme())){state.setText("Elige un vídeo local.");return;}
        int token=++generation;src=null;reset();state.setText("Leyendo vídeo…");cover.setVisibility(View.GONE);
        io.execute(()->{
            MediaMetadataRetriever r=new MediaMetadataRetriever();
            try{
                r.setDataSource(this,uri);
                long dur=Long.parseLong(r.extractMetadata(9));
                int w=Integer.parseInt(r.extractMetadata(18)),h=Integer.parseInt(r.extractMetadata(19));
                String rot=r.extractMetadata(24);
                boolean rotate="90".equals(rot)||"270".equals(rot);
                boolean sound="yes".equals(r.extractMetadata(16));
                if(dur<1||w<1||h<1)throw new IOException();
                long len=-1;String name="Vídeo";
                try(Cursor c=getContentResolver().query(uri,new String[]{OpenableColumns.DISPLAY_NAME,OpenableColumns.SIZE},null,null,null)){
                    if(c!=null&&c.moveToFirst()){if(!c.isNull(0))name=c.getString(0);if(!c.isNull(1))len=c.getLong(1);}
                }catch(Exception ignored){}
                String filename=name;long size=len;String type=getContentResolver().getType(uri);
                Bitmap thumb=null;
                try{thumb=r.getScaledFrameAtTime(0,2,Math.max(1,720*w/Math.max(w,h)),Math.max(1,720*h/Math.max(w,h)));}catch(Exception ignored){}
                Bitmap photo=thumb;
                handler.post(()->{if(token!=generation||isDestroyed())return;
                    src=uri;duration=dur;bytes=size;audio=sound;width=rotate?h:w;height=rotate?w:h;
                    mime=type!=null&&type.startsWith("video/")?type:"video/*";
                    title.setText(filename);info.setText((size>0?String.format(Locale.getDefault(),"%.1f MB  ·  ",size/1e6):"")+width+" × "+height+"  ·  "+Math.max(1,dur/1000)+" s");
                    if(photo!=null){cover.setImageBitmap(photo);cover.setVisibility(View.VISIBLE);}
                    choose.setText("Cambiar vídeo");reset();});
            }catch(Exception ex){handler.post(()->{if(token==generation)state.setText("No se pudo leer el vídeo. Prueba otro archivo.");});}
            finally{try{r.release();}catch(Exception ignored){}}
        });
    }
    void lock(boolean locked){
        choose.setEnabled(!locked);for(Button x:chips)x.setEnabled(!locked);
        if(locked)getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    }
    void start(){
        if(src==null)return;
        long total=limit()*8000L/duration;
        bitrate=(int)Math.min(36000000,total*94/100-(audio?96000:0)-12000);
        if(bitrate<60000){state.setText("El vídeo es muy largo. Elige más MB o recórtalo.");return;}
        working=true;tries=0;lock(true);action.setText("Cancelar");progress.setVisibility(View.VISIBLE);attempt();
    }
    void attempt(){
        int token=++generation;
        int side=bitrate>=4500000?1920:bitrate>=1800000?1280:bitrate>=850000?960:bitrate>=350000?640:384;
        double scale=Math.min(1,side/(double)Math.max(width,height));
        int w=Math.max(2,2*(int)Math.round(width*scale/2)),h=Math.max(2,2*(int)Math.round(height*scale/2));
        state.setText(tries==0?"Comprimiendo…":"Ajustando el tamaño…");progress.setProgress(0);
        temp=new File(getCacheDir(),"shared/ClipFit-"+System.currentTimeMillis()+"-"+mb+"MB.mp4");
        try{
            DefaultEncoderFactory factory=new DefaultEncoderFactory.Builder(this)
                .setRequestedVideoEncoderSettings(new VideoEncoderSettings.Builder().setBitrate(bitrate).build())
                .setRequestedAudioEncoderSettings(new AudioEncoderSettings.Builder().setBitrate(96000).build()).build();
            EditedMediaItem item=new EditedMediaItem.Builder(MediaItem.fromUri(src))
                .setEffects(new Effects(Collections.emptyList(),Collections.singletonList(
                    Presentation.createForWidthAndHeight(w,h,Presentation.LAYOUT_SCALE_TO_FIT)))).build();
            encoder=new Transformer.Builder(this).setVideoMimeType(MimeTypes.VIDEO_H264).setAudioMimeType(MimeTypes.AUDIO_AAC)
                .setEncoderFactory(factory).addListener(new Transformer.Listener(){
                    public void onCompleted(Composition c,ExportResult r){if(token==generation)finishFile();}
                    public void onError(Composition c,ExportResult r,ExportException e){
                        android.util.Log.e("ClipFit","Export error "+e.getErrorCodeName(),e);
                        if(token==generation)failed("No se pudo convertir este formato. Prueba otro vídeo.");}
                }).build();
            encoder.start(item,temp.getAbsolutePath());tick(token);
        }catch(Exception e){android.util.Log.e("ClipFit","Start failed",e);failed("No se pudo iniciar la compresión.");}
    }
    void tick(int token){
        if(token!=generation||encoder==null)return;
        ProgressHolder p=new ProgressHolder();
        if(encoder.getProgress(p)==Transformer.PROGRESS_STATE_AVAILABLE){
            progress.setIndeterminate(false);progress.setProgress(p.progress);
            state.setText((tries>0?"Ajustando":"Comprimiendo")+" · "+p.progress+" %");
        }else progress.setIndeterminate(true);
        handler.postDelayed(()->tick(token),300);
    }
    void finishFile(){
        encoder=null;long size=temp.length(),gap=limit()-size;
        if(size<=0){failed("El archivo está vacío.");return;}
        if(gap!=0&&gap<8){
            if(++tries>=4){failed("No cabe con esta calidad. Prueba un tamaño mayor.");return;}
            bitrate=Math.max(40000,(int)(bitrate*.87*limit()/size));temp.delete();attempt();return;
        }
        try{
            if(gap>0)try(RandomAccessFile out=new RandomAccessFile(temp,"rw")){
                out.seek(size);out.writeInt((int)gap);out.writeBytes("free");out.setLength(limit());
            }
            if(temp.length()!=limit())throw new IOException();
            result=FileProvider.getUriForFile(this,getPackageName()+".files",temp);
            working=false;lock(false);progress.setVisibility(View.GONE);state.setText("Listo · "+mb+" MB exactos");
            action.setText("Compartir vídeo");save.setVisibility(View.VISIBLE);
        }catch(Exception e){failed("No se pudo preparar el archivo. Comprueba el espacio disponible.");}
    }
    void failed(String reason){
        ++generation;encoder=null;if(temp!=null)temp.delete();working=false;lock(false);reset();state.setText(reason);
    }
    void cancel(){++generation;if(encoder!=null)encoder.cancel();failed("Compresión cancelada");}
    void share(){
        Intent send=new Intent(Intent.ACTION_SEND).setType(result.equals(src)?mime:"video/mp4")
            .putExtra(Intent.EXTRA_STREAM,result)
            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        send.setClipData(ClipData.newRawUri("ClipFit",result));startActivity(Intent.createChooser(send,"Compartir vídeo"));
    }
    void saveVideo(){
        copying=true;lock(true);save.setEnabled(false);save.setText("Guardando…");
        File file=temp;
        io.execute(()->{
            ContentResolver cr=getContentResolver();Uri dst=null;boolean success=false;
            try{
                ContentValues v=new ContentValues();
                v.put(MediaStore.Video.Media.DISPLAY_NAME,file.getName());v.put(MediaStore.Video.Media.MIME_TYPE,"video/mp4");
                v.put(MediaStore.Video.Media.RELATIVE_PATH,"Movies/ClipFit");v.put(MediaStore.Video.Media.IS_PENDING,1);
                dst=cr.insert(MediaStore.Video.Media.EXTERNAL_CONTENT_URI,v);
                try(InputStream in=new FileInputStream(file);OutputStream out=cr.openOutputStream(dst)){
                    byte[] buf=new byte[65536];int n;while((n=in.read(buf))!=-1)out.write(buf,0,n);}
                v.clear();v.put(MediaStore.Video.Media.IS_PENDING,0);success=cr.update(dst,v,null,null)>0;
            }catch(Exception ignored){}
            if(!success&&dst!=null)try{cr.delete(dst,null,null);}catch(Exception ignored){}
            boolean ok=success;
            handler.post(()->{if(isDestroyed())return;copying=false;lock(false);save.setEnabled(!ok);
                save.setText(ok?"Guardado en Movies/ClipFit":"Reintentar guardado");});
        });
    }
    @Override protected void onDestroy(){
        ++generation;if(encoder!=null){encoder.cancel();if(temp!=null)temp.delete();}
        io.shutdown();super.onDestroy();
    }
}
