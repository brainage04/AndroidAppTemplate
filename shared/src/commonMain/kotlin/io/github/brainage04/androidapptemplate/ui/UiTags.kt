package io.github.brainage04.androidapptemplate.ui

import androidx.compose.runtime.Composable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag

/** First part of every automation id: the last segment of the application id, provided once by [App]. */
val LocalUiTagPrefix = staticCompositionLocalOf { "app" }

private val UNSAFE_ID_CHARS = Regex("[^A-Za-z0-9_:+-]")

/** Publishes every tag below it as the view resource id that UiAutomator and tools/ui-align-gate read. */
internal expect fun Modifier.exposeTags(): Modifier

/** `<prefix>.<screen>.<role>[.<id>]`, the id `ui-align-gate` and UiAutomator read (see [exposeTags]). */
fun uiTagId(prefix: String, screen: String, role: String, id: String? = null): String =
    if (id.isNullOrEmpty()) "$prefix.$screen.$role" else "$prefix.$screen.$role.${id.replace(UNSAFE_ID_CHARS, "_")}"

@Composable
fun Modifier.uiTag(screen: String, role: String, id: String? = null): Modifier =
    testTag(uiTagId(LocalUiTagPrefix.current, screen, role, id))
