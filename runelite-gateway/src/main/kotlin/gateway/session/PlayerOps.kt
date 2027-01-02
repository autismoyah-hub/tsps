package gateway.session

private const val TSPS_TRADE = 2
private const val CLIENT_TRADE = 4

/**
 * The official client's player options against tsps's. Clicking a trade request in the chatbox
 * (scripts 84, 86 and 7822) sends OPPLAYER4 for the player who asked, live's Trade with; tsps
 * trades on option 2 and puts the Duel Arena's Challenge on 4. The gateway swaps 2 and 4 both
 * ways, so Trade with is option 4 as on live, and Challenge shows on 2.
 *
 * In the Emir's Arena tsps has live's own numbers: it empties 2 and puts Trade with (or Load-outs)
 * on 4. While its 2 is empty nothing is swapped.
 */
class PlayerOps {
    private var tradeEmptied = false

    /** tsps's PLAYER_OPTION for [tspsOp], before it is numbered: an emptied trade slot ends the swap. */
    fun onOption(tspsOp: Int, text: String?) {
        if (tspsOp == TSPS_TRADE) tradeEmptied = text == null
    }

    /** The client's option for tsps's PLAYER_OPTION slot. */
    fun toClient(tspsOp: Int): Int = swap(tspsOp)

    /** tsps's option for the client's OPPLAYER. */
    fun toTsps(clientOp: Int): Int = swap(clientOp)

    private fun swap(op: Int): Int =
        when {
            tradeEmptied -> op
            op == TSPS_TRADE -> CLIENT_TRADE
            op == CLIENT_TRADE -> TSPS_TRADE
            else -> op
        }
}
