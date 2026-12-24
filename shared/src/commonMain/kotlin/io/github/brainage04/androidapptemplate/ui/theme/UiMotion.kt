package io.github.brainage04.androidapptemplate.ui.theme

import androidx.compose.animation.EnterTransition
import androidx.compose.animation.ExitTransition
import androidx.compose.animation.core.CubicBezierEasing
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.scaleIn
import androidx.compose.foundation.interaction.InteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.graphicsLayer

/**
 * Motion tokens. Every duration stays at or under [MAX_MS], an element enters from [ENTER_SCALE] with a fade (never from
 * zero), and a press scales to [PRESS_SCALE]. With the system animation scale at 0 nothing moves: presses do not scale and
 * transitions are fades.
 */
object UiMotion {
    const val PRESS_MS = 120
    const val ENTER_MS = 220
    const val EXIT_MS = 160
    const val MAX_MS = 300
    const val PRESS_SCALE = 0.97f
    const val ENTER_SCALE = 0.95f

    /** cubic-bezier(0.23, 1, 0.32, 1): fast start, long settle, for things that appear or respond. */
    val easeOut = CubicBezierEasing(0.23f, 1f, 0.32f, 1f)

    fun enter(reducedMotion: Boolean): EnterTransition {
        val fade = fadeIn(tween(ENTER_MS, easing = easeOut))
        return if (reducedMotion) fade else fade + scaleIn(tween(ENTER_MS, easing = easeOut), initialScale = ENTER_SCALE)
    }

    fun exit(): ExitTransition = fadeOut(tween(EXIT_MS, easing = easeOut))
}

/** True when the user turned system animations off; follows the setting while the screen is open. */
@Composable
expect fun rememberReducedMotion(): Boolean

/** Scales to [UiMotion.PRESS_SCALE] while [interactionSource] is pressed. */
@Composable
fun Modifier.pressScale(interactionSource: InteractionSource): Modifier {
    val reducedMotion = rememberReducedMotion()
    val pressed by interactionSource.collectIsPressedAsState()
    val scale by animateFloatAsState(
        targetValue = if (pressed && !reducedMotion) UiMotion.PRESS_SCALE else 1f,
        animationSpec = tween(UiMotion.PRESS_MS, easing = UiMotion.easeOut),
        label = "press",
    )
    return graphicsLayer {
        scaleX = scale
        scaleY = scale
    }
}
