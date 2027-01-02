package gateway.session

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Test

/** Trade with is the client's option 4, as on live, while tsps trades on 2. */
class PlayerOpsTest {
    private val ops = PlayerOps()

    @Test
    fun `the chatbox's trade click reaches tsps as its trade option`() {
        // Scripts 84, 86 and 7822 send OPPLAYER4 for "Accept trade".
        assertEquals(2, ops.toTsps(4))
        assertEquals(4, ops.toClient(2))
    }

    @Test
    fun `tsps's option 4 shows on the client's 2 and comes back as 4`() {
        assertEquals(2, ops.toClient(4))
        assertEquals(4, ops.toTsps(2))
    }

    @Test
    fun `the other options keep their number`() {
        for (op in listOf(1, 3, 5, 6, 7, 8)) {
            assertEquals(op, ops.toClient(op))
            assertEquals(op, ops.toTsps(op))
        }
    }

    @Test
    fun `while tsps's trade slot is empty its option 4 is the client's 4`() {
        // Into the Emir's Arena: 2 is emptied, then 4 is Trade with or Load-outs.
        ops.onOption(2, null)
        for (op in 1..8) {
            assertEquals(op, ops.toClient(op))
            assertEquals(op, ops.toTsps(op))
        }
        // Out of it: Trade with is tsps's 2 again, before its 4 is emptied.
        ops.onOption(2, "Trade with")
        assertEquals(4, ops.toClient(2))
        assertEquals(2, ops.toClient(4))
        assertEquals(2, ops.toTsps(4))
    }

    @Test
    fun `an emptied option 4 alone keeps the swap`() {
        ops.onOption(4, null)
        assertEquals(4, ops.toClient(2))
        assertEquals(2, ops.toTsps(4))
    }
}
