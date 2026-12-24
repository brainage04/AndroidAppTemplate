package io.github.brainage04.androidapptemplate

import androidx.compose.ui.graphics.painter.BitmapPainter
import androidx.compose.ui.graphics.painter.Painter
import androidx.compose.ui.window.singleWindowApplication
import io.github.brainage04.androidapptemplate.resources.Res
import io.github.brainage04.androidapptemplate.resources.app_name
import io.github.brainage04.androidapptemplate.ui.App
import kotlinx.coroutines.runBlocking
import org.jetbrains.compose.resources.decodeToImageBitmap
import org.jetbrains.compose.resources.getString

fun main() = singleWindowApplication(title = runBlocking { getString(Res.string.app_name) }, icon = icon()) {
    App(tagPrefix = "desktop")
}

private fun icon(): Painter = checkNotNull(object {}.javaClass.getResourceAsStream("/icon.png")) { "icon.png is missing from the app" }
    .use { BitmapPainter(it.readAllBytes().decodeToImageBitmap()) }
