package com.example.glasses

import android.Manifest
import android.content.Intent
import android.graphics.BitmapFactory
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.speech.RecognizerIntent
import android.speech.tts.TextToSpeech
import android.view.ViewGroup
import android.widget.*
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.ActivityCompat
import java.util.Locale

/** Minimal companion UI: connect, take photo, ask the AI by voice (with the last photo), enable route forwarding. */
class MainActivity : AppCompatActivity() {
    private lateinit var status: TextView
    private lateinit var preview: ImageView
    private lateinit var tts: TextToSpeech
    private var lastPhoto: ByteArray? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        tts = TextToSpeech(this) { tts.language = Locale.getDefault() }
        val col = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(32, 32, 32, 32) }
        fun btn(label: String, f: () -> Unit) = Button(this).apply { text = label; setOnClickListener { f() } }.also { col.addView(it) }
        status = TextView(this).apply { text = "Not connected" }; col.addView(status)
        btn("Connect to glasses") { askPermissions(); GlassesBle.connect(this) }
        btn("Take photo") { GlassesBle.requestPhoto() }
        btn("Ask AI (voice, uses last photo)") { listen() }
        btn("Enable route forwarding") { startActivity(Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS)) }
        btn("Test: show text on glasses") { GlassesBle.showText("<- LEFT|200 m") }
        preview = ImageView(this).apply { layoutParams = ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 600) }
        col.addView(preview); setContentView(ScrollView(this).apply { addView(col) })

        GlassesBle.onStatus = { status.text = it }
        GlassesBle.onPhoto = { jpg ->
            lastPhoto = jpg
            preview.setImageBitmap(BitmapFactory.decodeByteArray(jpg, 0, jpg.size))
            status.text = "Photo received (${jpg.size / 1024} KB)"
        }
    }

    private fun askPermissions() {
        val p = if (Build.VERSION.SDK_INT >= 31)
            arrayOf(Manifest.permission.BLUETOOTH_SCAN, Manifest.permission.BLUETOOTH_CONNECT)
        else arrayOf(Manifest.permission.ACCESS_FINE_LOCATION)
        ActivityCompat.requestPermissions(this, p, 1)
    }

    private fun listen() {
        val i = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
            .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
        @Suppress("DEPRECATION") startActivityForResult(i, 42)
    }

    @Deprecated("Fine for a starter app")
    override fun onActivityResult(req: Int, res: Int, data: Intent?) {
        super.onActivityResult(req, res, data)
        val q = data?.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS)?.firstOrNull() ?: return
        status.text = "You: $q"
        val photo = lastPhoto
        Thread {
            val a = try { AiClient.ask(q, photo) } catch (e: Exception) { "Error: ${e.javaClass.simpleName}" }
            runOnUiThread {
                status.text = "You: $q\nAI: $a"
                GlassesBle.showText(a.replace(". ", "|").take(60))
                tts.speak(a, TextToSpeech.QUEUE_FLUSH, null, "ai")
            }
        }.start()
    }
}
