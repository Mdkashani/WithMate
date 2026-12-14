package com.withmate.app

import android.app.Application
import io.flutter.FlutterInjector
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.embedding.engine.FlutterEngineCache
import io.flutter.embedding.engine.dart.DartExecutor
import io.flutter.plugin.common.MethodChannel

/**
 * Keeps a headless FlutterEngine alive for the native accessibility service.
 * The Dart entry point is a top-level function annotated with
 * @pragma("vm:entry-point") in lib/main.dart.
 */
class WithMateApplication : Application() {

    companion object {
        const val BACKGROUND_ENGINE_ID = "withmate_background_engine"
        private const val BRIDGE_CHANNEL = "com.withmate.app/isolate_bridge"

        fun sendToBackgroundIsolate(method: String, arguments: Any?) {
            val engine = FlutterEngineCache.getInstance().get(BACKGROUND_ENGINE_ID) ?: return
            MethodChannel(engine.dartExecutor.binaryMessenger, BRIDGE_CHANNEL)
                .invokeMethod(method, arguments)
        }
    }

    override fun onCreate() {
        super.onCreate()

        val engine = FlutterEngine(this)
        val appBundlePath = FlutterInjector.instance()
            .flutterLoader()
            .findAppBundlePath()

        engine.dartExecutor.executeDartEntrypoint(
            DartExecutor.DartEntrypoint(
                appBundlePath,
                "backgroundServiceMain"
            )
        )
        FlutterEngineCache.getInstance().put(BACKGROUND_ENGINE_ID, engine)
    }
}
