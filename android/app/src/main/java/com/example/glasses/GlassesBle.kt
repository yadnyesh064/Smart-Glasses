package com.example.glasses

import android.annotation.SuppressLint
import android.bluetooth.*
import android.bluetooth.le.*
import android.content.Context
import android.os.Handler
import android.os.Looper
import java.io.ByteArrayOutputStream
import java.util.UUID

/** BLE link to the glasses. Protocol matches firmware/glasses_v1. */
@SuppressLint("MissingPermission")  // permissions are requested in MainActivity
object GlassesBle {
    private val SVC = UUID.fromString("6e400001-b5a3-f393-e0a9-e50e24dcca9e")
    private val RX = UUID.fromString("6e400002-b5a3-f393-e0a9-e50e24dcca9e") // phone -> glasses
    private val TX = UUID.fromString("6e400003-b5a3-f393-e0a9-e50e24dcca9e") // glasses -> phone
    private val CCCD = UUID.fromString("00002902-0000-1000-8000-00805f9b34fb")
    private val main = Handler(Looper.getMainLooper())

    private var gatt: BluetoothGatt? = null
    private var rx: BluetoothGattCharacteristic? = null
    private var imgBuf: ByteArrayOutputStream? = null
    private var imgExpected = 0

    var onStatus: (String) -> Unit = {}
    var onPhoto: (ByteArray) -> Unit = {}
    val connected get() = rx != null

    fun connect(ctx: Context) {
        val adapter = (ctx.getSystemService(Context.BLUETOOTH_SERVICE) as BluetoothManager).adapter
        val scanner = adapter.bluetoothLeScanner ?: return onStatus("Bluetooth is off")
        onStatus("Scanning...")
        val cb = object : ScanCallback() {
            override fun onScanResult(type: Int, r: ScanResult) {
                scanner.stopScan(this)
                gatt = r.device.connectGatt(ctx, false, gattCb)
            }
        }
        scanner.startScan(listOf(ScanFilter.Builder().setServiceUuid(android.os.ParcelUuid(SVC)).build()),
            ScanSettings.Builder().build(), cb)
    }

    /** Show text on the glasses. Use '|' for a new line (about 10 chars per line, 2-3 lines). */
    fun showText(text: String) = write(text.take(60).toByteArray())
    fun requestPhoto() = write("PHOTO".toByteArray())

    @Suppress("DEPRECATION")
    private fun write(bytes: ByteArray) {
        val c = rx ?: return
        c.value = bytes
        c.writeType = BluetoothGattCharacteristic.WRITE_TYPE_DEFAULT
        gatt?.writeCharacteristic(c)
    }

    private val gattCb = object : BluetoothGattCallback() {
        override fun onConnectionStateChange(g: BluetoothGatt, status: Int, newState: Int) {
            if (newState == BluetoothProfile.STATE_CONNECTED) g.requestMtu(247)
            else { rx = null; main.post { onStatus("Disconnected") } }
        }
        override fun onMtuChanged(g: BluetoothGatt, mtu: Int, status: Int) { g.discoverServices() }
        @Suppress("DEPRECATION")
        override fun onServicesDiscovered(g: BluetoothGatt, status: Int) {
            val s = g.getService(SVC)
            if (s == null) { main.post { onStatus("Glasses service not found") }; return }
            rx = s.getCharacteristic(RX)
            val tx = s.getCharacteristic(TX)
            g.setCharacteristicNotification(tx, true)
            tx.getDescriptor(CCCD).apply { value = BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE; g.writeDescriptor(this) }
            main.post { onStatus("Connected") }
        }
        @Suppress("DEPRECATION")
        override fun onCharacteristicChanged(g: BluetoothGatt, c: BluetoothGattCharacteristic) {
            val d = c.value ?: return
            val s = String(d, Charsets.ISO_8859_1)
            when {
                imgBuf == null && s.startsWith("IMG:") -> {
                    imgExpected = s.removePrefix("IMG:").trim().toIntOrNull() ?: 0
                    imgBuf = ByteArrayOutputStream()
                }
                imgBuf != null && d.size == 3 && s == "END" -> {
                    val bytes = imgBuf!!.toByteArray(); imgBuf = null
                    main.post { if (bytes.size == imgExpected) onPhoto(bytes) else onStatus("Photo incomplete (${bytes.size}/$imgExpected)") }
                }
                imgBuf != null -> imgBuf!!.write(d)
            }
        }
    }
}
