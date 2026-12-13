package com.example.glasses

import android.util.Base64
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

/** Calls server/ai_proxy.py. Set SERVER_URL and SECRET to your own values (do not publish them). */
object AiClient {
    const val SERVER_URL = "http://192.168.1.10:8080/ask"   // change me; use HTTPS when away from home
    const val SECRET = "change-me"                           // must equal PROXY_SECRET on the server

    /** Blocking: call from a background thread. */
    fun ask(question: String, jpeg: ByteArray?): String {
        val body = JSONObject().put("question", question)
        if (jpeg != null) body.put("image_b64", Base64.encodeToString(jpeg, Base64.NO_WRAP))
        val c = URL(SERVER_URL).openConnection() as HttpURLConnection
        c.requestMethod = "POST"; c.doOutput = true; c.connectTimeout = 15000; c.readTimeout = 60000
        c.setRequestProperty("content-type", "application/json"); c.setRequestProperty("X-Proxy-Secret", SECRET)
        c.outputStream.use { it.write(body.toString().toByteArray()) }
        val stream = if (c.responseCode in 200..299) c.inputStream else c.errorStream
        val txt = stream.bufferedReader().readText()
        return JSONObject(txt).optString("answer", "Error: " + JSONObject(txt).optString("error", "unknown"))
    }
}
