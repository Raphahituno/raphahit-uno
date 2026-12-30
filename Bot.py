bot.py
import os
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes
)

TOKEN = os.getenv("BOT_TOKEN")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    mensagem = (
        "🎮 BEM-VINDO AO RAPHAHIT UNO!\n\n"
        "🃏 Prepare suas cartas!\n"
        "Digite /jogar para começar.\n\n"
        "🔥 Diversão para todos!"
    )
    await update.message.reply_text(mensagem)

async def ajuda(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🃏 RAPHAHIT UNO\n\n"
        "/start - Iniciar\n"
        "/jogar - Criar partida\n"
        "/entrar - Entrar na partida\n"
        "/mao - Ver suas cartas\n"
        "/sair - Sair da partida\n"
        "/placar - Ver ranking"
    )

def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("ajuda", ajuda))

    print("RAPHAHIT UNO está funcionando!")

    app.run_polling()

if __name__ == "__main__":
    main()
