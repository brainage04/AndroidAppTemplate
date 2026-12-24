package io.github.brainage04.androidapptemplate

import androidx.compose.ui.window.ComposeUIViewController
import io.github.brainage04.androidapptemplate.ui.App
import platform.UIKit.UIViewController

fun mainViewController(): UIViewController = ComposeUIViewController { App(tagPrefix = "ios") }
