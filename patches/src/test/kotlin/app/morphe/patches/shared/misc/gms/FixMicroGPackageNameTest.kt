package app.morphe.patches.shared.misc.gms

import kotlin.test.Test
import kotlin.test.assertEquals

class FixMicroGPackageNameTest {
    private val youtube = "com.google.android.youtube"
    private val music = "com.google.android.apps.youtube.music"

    @Test
    fun prefixIsAdded() {
        assertEquals("app.gtube.whatever.clone", fixMicroGPackageName("whatever.clone", youtube))
        assertEquals("app.gtube.whatever.clone", fixMicroGPackageName("whatever.clone", music))
        assertEquals("app.gtube.app.revanced.android.youtube", fixMicroGPackageName("app.revanced.android.youtube", youtube))
    }

    @Test
    fun prefixMustEndWithDot() {
        assertEquals("app.gtube.app.morphed.clone", fixMicroGPackageName("app.morphed.clone", youtube))
        assertEquals("app.gtube.app.morphe", fixMicroGPackageName("app.morphe", youtube))
    }

    @Test
    fun prefixIsNotAddedTwice() {
        assertEquals("app.gtube.android.youtube", fixMicroGPackageName("app.gtube.android.youtube", youtube))
        val prefixed = fixMicroGPackageName("whatever.clone", youtube)
        assertEquals(prefixed, fixMicroGPackageName(prefixed, youtube))
    }

    @Test
    fun originalPackageNameIsUnchanged() {
        assertEquals(youtube, fixMicroGPackageName(youtube, youtube))
        assertEquals(music, fixMicroGPackageName(music, music))
    }

    @Test
    fun prefixIsAddedToTheOriginalPackageNameOfAnotherApp() {
        assertEquals("app.gtube.$music", fixMicroGPackageName(music, youtube))
        assertEquals("app.gtube.$youtube", fixMicroGPackageName(youtube, music))
    }
}
