import asyncio, logging, os, uuid
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from langgraph.types import Command
from langgraph.errors import GraphRecursionError
from src.team import graph
from src.tools import format_menu

log = logging.getLogger("team")
OWNER_CHAT_ID = int(os.getenv("OWNER_CHAT_ID") or 0)
pending = {}

def run_team(payload, tid):
    return graph.invoke(payload, {"configurable": {"thread_id": tid}, "recursion_limit": 15})

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Welcome to our tailoring shop! Ask about services or place an order. Use /menu to see our services.")

async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(format_menu())

async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"Your Telegram chat ID is {update.effective_chat.id}")

async def on_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat.id
    message = update.message.text.strip()
    if message.lower().startswith("owner:"):
        message = message[6:].strip()
    is_owner = bool(OWNER_CHAT_ID and chat == OWNER_CHAT_ID)
    if is_owner:
        message = "Owner: " + message
    tid = str(uuid.uuid4())
    log.info("telegram: new request from %s", "owner" if is_owner else "customer")
    try:
        result = await asyncio.to_thread(run_team, {"message": message, "done": []}, tid)
    except GraphRecursionError:
        log.exception("graph recursion limit reached")
        await update.message.reply_text("The team took too long. The owner will follow up.")
        return
    except Exception:
        log.exception("team request failed")
        await update.message.reply_text("Something went wrong. Please try again.")
        return

    if "__interrupt__" in result:
        order = result["__interrupt__"][0].value["order"]
        if not OWNER_CHAT_ID:
            log.warning("OWNER_CHAT_ID is 0; cannot send approval buttons")
            await update.message.reply_text("Owner chat ID is not configured yet. Please send /myid from the owner account and set OWNER_CHAT_ID in .env.")
            return
        pending[tid] = chat
        buttons = InlineKeyboardMarkup([[
            InlineKeyboardButton("Approve", callback_data=f"yes|{tid}"),
            InlineKeyboardButton("Decline", callback_data=f"no|{tid}"),
        ]])
        await context.bot.send_message(
            OWNER_CHAT_ID,
            f"New tailoring order:\n{order['customer_name']} · {order['quantity']} x {order['garment']}\n"
            f"{order['service']} · delivery {order['delivery_date']}\nEstimate: {order['estimated_total']}",
            reply_markup=buttons,
        )
        await update.message.reply_text("Your order request has been sent to the shop owner for approval.")
    else:
        await update.message.reply_text(result.get("reply", "Thank you!"))

async def on_approval(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    if not OWNER_CHAT_ID or q.from_user.id != OWNER_CHAT_ID:
        await q.answer("Only the shop owner can approve orders.", show_alert=True)
        return
    await q.answer()
    answer, tid = q.data.split("|", 1)
    customer = pending.pop(tid, None)
    if customer is None:
        await q.edit_message_text("This order was already handled or expired.")
        return
    try:
        result = await asyncio.to_thread(run_team, Command(resume=answer), tid)
        await q.edit_message_text(q.message.text + ("\n\nAPPROVED" if answer == "yes" else "\n\nDECLINED"))
        await context.bot.send_message(customer, result.get("reply", "Your order was processed."))
    except Exception:
        log.exception("approval processing failed")
        await q.edit_message_text(q.message.text + "\n\nERROR: check team.log")
        await context.bot.send_message(customer, "We could not complete the approval. The owner will follow up.")
