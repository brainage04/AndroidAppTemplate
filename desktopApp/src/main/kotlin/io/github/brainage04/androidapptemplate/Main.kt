package io.github.brainage04.androidapptemplate

import androidx.compose.ui.window.singleWindowApplication
import io.github.brainage04.androidapptemplate.resources.Res
import io.github.brainage04.androidapptemplate.resources.app_name
import io.github.brainage04.androidapptemplate.ui.App
import kotlinx.coroutines.runBlocking
import org.jetbrains.compose.resources.getString

fun main() = singleWindowApplication(title = runBlocking { getString(Res.string.app_name) }) {
    App(tagPrefix = "desktop")
}
