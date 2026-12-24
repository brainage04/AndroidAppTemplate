package io.github.brainage04.androidapptemplate.ui.theme

import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp

/** Spacing steps. Padding and gaps use these, never loose numbers, so edges and rhythm stay on one grid. */
object UiSpacing {
    val xs: Dp = 4.dp
    val sm: Dp = 8.dp
    val md: Dp = 12.dp
    val lg: Dp = 16.dp
    val xl: Dp = 24.dp
    val xxl: Dp = 32.dp
}

object UiSizes {
    /** Smallest touch target (WCAG 2.5.8 asks 24 dp, Material 48 dp). */
    val minTouchTarget: Dp = 48.dp
    val listRowMinHeight: Dp = 56.dp
    val icon: Dp = 24.dp
    val stateIcon: Dp = 48.dp
}

object UiShapes {
    val card = RoundedCornerShape(16.dp)
    val chip = RoundedCornerShape(8.dp)
}

/** One entry point for the design tokens: `UiTheme.spacing.lg`, `UiTheme.sizes.minTouchTarget`, `UiTheme.shapes.card`. */
object UiTheme {
    val spacing = UiSpacing
    val sizes = UiSizes
    val shapes = UiShapes
}
