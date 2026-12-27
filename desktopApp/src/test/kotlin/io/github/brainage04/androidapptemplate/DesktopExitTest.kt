package io.github.brainage04.androidapptemplate

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DesktopExitTest {
    @Test
    fun linuxExitsOnceAfterWindowCleanup() {
        val events = mutableListOf<String>()
        runDesktopApp("Linux", { events.add("exit $it") }) { exitProcessOnExit ->
            assertFalse(exitProcessOnExit)
            events.add("closed")
        }
        assertEquals(listOf("closed", "exit 0"), events)
    }

    @Test
    fun otherPlatformsLeaveExitToCompose() {
        for (os in listOf("Mac OS X", "Windows 11")) {
            var composeExits = false
            runDesktopApp(os, { error("Unexpected Linux exit on $os") }) { composeExits = it }
            assertTrue(composeExits)
        }
    }
}
