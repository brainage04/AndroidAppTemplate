package io.github.brainage04.androidapptemplate.ui.theme

import android.util.TypedValue
import android.view.ContextThemeWrapper
import androidx.activity.ComponentActivity
import androidx.compose.material3.MaterialTheme
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.luminance
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import io.github.brainage04.androidapptemplate.R
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

private const val DARK_LUMINANCE = 0.2f
private const val LIGHT_LUMINANCE = 0.8f

/** The app follows the device's dark mode: night gets the dark scheme and window, day the light ones. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35])
class SystemDarkModeTest {
    @get:Rule
    val compose = createAndroidComposeRule<ComponentActivity>()

    private fun backgroundOf(dynamicColor: Boolean): Color {
        var background = Color.Unspecified
        compose.setContent {
            AppTheme(dynamicColor = dynamicColor) { background = MaterialTheme.colorScheme.background }
        }
        compose.waitForIdle()
        return background
    }

    private fun windowBackground(): Int {
        val value = TypedValue()
        val themed = ContextThemeWrapper(compose.activity, R.style.Theme_AndroidAppTemplate)
        assertTrue(themed.theme.resolveAttribute(android.R.attr.windowBackground, value, true))
        return value.data
    }

    @Test
    @Config(qualifiers = "night")
    fun nightDeviceGetsDarkSchemeAndWindow() {
        assertTrue(backgroundOf(dynamicColor = false).luminance() < DARK_LUMINANCE)
        assertTrue(Color(windowBackground()).luminance() < DARK_LUMINANCE)
    }

    @Test
    @Config(qualifiers = "notnight")
    fun dayDeviceGetsLightSchemeAndWindow() {
        assertTrue(backgroundOf(dynamicColor = false).luminance() > LIGHT_LUMINANCE)
        assertTrue(Color(windowBackground()).luminance() > LIGHT_LUMINANCE)
    }
}
