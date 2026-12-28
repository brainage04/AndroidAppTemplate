package io.github.brainage04.androidapptemplate.ui

import android.os.Bundle
import android.os.Parcel
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertIsNotEnabled
import androidx.compose.ui.test.hasSetTextAction
import androidx.compose.ui.test.junit4.createEmptyComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performTextInput
import io.github.brainage04.androidapptemplate.MainActivity
import org.junit.After
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Robolectric
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.android.controller.ActivityController
import org.robolectric.annotation.Config

/** Android closes an app in the background and starts it again, here on a phone turned sideways, with nothing but the state it saved. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35], qualifiers = "w411dp-h891dp")
class TypedTextTest {
    @get:Rule
    val compose = createEmptyComposeRule()

    private lateinit var activity: ActivityController<MainActivity>

    @Before
    fun open() {
        activity = Robolectric.buildActivity(MainActivity::class.java).setup()
    }

    @After
    fun close() {
        activity.close()
    }

    private fun closeAndRestore(qualifiers: String = "w891dp-h411dp-land") {
        val state = Bundle()
        activity.pause().stop().saveInstanceState(state).destroy()
        val parcel = Parcel.obtain()
        state.writeToParcel(parcel, 0)
        parcel.setDataPosition(0)
        val saved = parcel.readBundle(MainActivity::class.java.classLoader)
        parcel.recycle()
        RuntimeEnvironment.setQualifiers(qualifiers)
        activity = Robolectric.buildActivity(MainActivity::class.java).setup(saved)
    }

    @Test
    fun cancelledDraftStaysDiscardedAfterRestoringInArabicNightMode() {
        compose.onNodeWithText("Add item").performClick()
        compose.onNode(hasSetTextAction()).performTextInput("Orchard")
        compose.onNodeWithText("Cancel").performClick()
        compose.onNode(hasSetTextAction()).assertDoesNotExist()
        closeAndRestore("ar-ldrtl-w411dp-h891dp-port-night")
        compose.onNodeWithText("Nothing here yet").assertIsDisplayed()
        compose.onNode(hasSetTextAction()).assertDoesNotExist()
        compose.onNodeWithText("Add item").performClick()
        compose.onNodeWithText("Orchard").assertDoesNotExist()
        compose.onNodeWithText("Add").assertIsNotEnabled()
    }

    @Test
    fun aHalfTypedNameAndItsDialogComeBack() {
        compose.onNodeWithText("Add item").performClick()
        compose.onNode(hasSetTextAction()).performTextInput("Orchard")
        closeAndRestore()
        compose.onNodeWithText("Orchard").assertIsDisplayed()
        compose.onNodeWithText("Add").performClick()
        compose.onNode(hasSetTextAction()).assertDoesNotExist()
        closeAndRestore()
        compose.onNode(hasSetTextAction()).assertDoesNotExist()
        compose.onNodeWithText("Orchard").assertIsDisplayed()
    }
}
