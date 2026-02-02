#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🎲 Mafia O'yini Bot
Klassik Mafia o'yini Telegram guruhlar uchun
"""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
import random
import logging
from collections import defaultdict

# Logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# O'yin holatlari
games = {}

# Rollar
ROLES = {
    'mafia': '🔪 Mafia',
    'doctor': '💊 Doktor',
    'sheriff': '👮 Sherrif',
    'civilian': '👤 Oddiy fuqaro'
}

class MafiaGame:
    """Mafia o'yini klassi"""
    
    def __init__(self, chat_id):
        self.chat_id = chat_id
        self.players = {}  # user_id: {name, role, alive}
        self.stage = 'waiting'  # waiting, night, day, voting, finished
        self.day_number = 0
        self.votes = {}
        self.night_actions = {}
        
    def add_player(self, user_id, name):
        """O'yinchi qo'shish"""
        if user_id not in self.players:
            self.players[user_id] = {
                'name': name,
                'role': None,
                'alive': True
            }
            return True
        return False
    
    def remove_player(self, user_id):
        """O'yinchini olib tashlash"""
        if user_id in self.players:
            del self.players[user_id]
            return True
        return False
    
    def get_alive_players(self):
        """Tirik o'yinchilar"""
        return {uid: p for uid, p in self.players.items() if p['alive']}
    
    def assign_roles(self):
        """Rollarni tarqatish"""
        player_ids = list(self.players.keys())
        random.shuffle(player_ids)
        
        num_players = len(player_ids)
        
        # Rol tarqatish (minimum 4 o'yinchi kerak)
        if num_players < 4:
            return False
        
        # Mafia soni
        num_mafia = max(1, num_players // 4)
        
        # Rollar
        roles = ['mafia'] * num_mafia
        roles.append('doctor')
        roles.append('sheriff')
        
        # Qolganlar - oddiy fuqarolar
        while len(roles) < num_players:
            roles.append('civilian')
        
        # Tarqatish
        for i, player_id in enumerate(player_ids):
            self.players[player_id]['role'] = roles[i]
        
        return True
    
    def check_game_end(self):
        """O'yin tugaganini tekshirish"""
        alive = self.get_alive_players()
        
        mafia_count = sum(1 for p in alive.values() if p['role'] == 'mafia')
        civilian_count = len(alive) - mafia_count
        
        if mafia_count == 0:
            return 'civilians'  # Fuqarolar yutdi
        elif mafia_count >= civilian_count:
            return 'mafia'  # Mafia yutdi
        
        return None


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Bot boshlanganda"""
    welcome_text = (
        "🎲 *Mafia O'yini Bot*\n\n"
        "Klassik Mafia o'yinini Telegram guruhlarida o'ynang!\n\n"
        "📖 *O'yin haqida:*\n"
        "Mafia - bu ijtimoiy deduktiv o'yin. O'yinchilar ikki guruhga bo'linadi:\n"
        "• 🔪 Mafia - har kecha kimnidir o'ldiradi\n"
        "• 👥 Fuqarolar - mafiyani topishga harakat qiladi\n\n"
        "🎭 *Rollar:*\n"
        "• 🔪 *Mafia* - Kechasi odamlarni o'ldiradi\n"
        "• 💊 *Doktor* - Kechasi kimnidir saqlab qoladi\n"
        "• 👮 *Sherrif* - Kechasi kimnidir tekshiradi\n"
        "• 👤 *Oddiy fuqaro* - Ovoz beradi va gapiradi\n\n"
        "🎯 *Maqsad:*\n"
        "• Fuqarolar: Barcha mafiyani topish\n"
        "• Mafia: Fuqarolar sonini kamaytirib, ko'pchilikka aylaning\n\n"
        "🎮 *Qanday o'ynash:*\n"
        "1️⃣ Guruhda /newgame buyrug'ini yuboring\n"
        "2️⃣ O'yinchillar /join bilan qo'shiladi\n"
        "3️⃣ /startgame bilan boshlang (min 4 o'yinchi)\n"
        "4️⃣ Kecha/Kunduz siklida o'ynang\n\n"
        "📝 *Buyruqlar:*\n"
        "/newgame - Yangi o'yin boshlash\n"
        "/join - O'yinga qo'shilish\n"
        "/leave - O'yindan chiqish\n"
        "/players - O'yinchilar ro'yxati\n"
        "/startgame - O'yinni boshlash\n"
        "/rules - To'liq qoidalar\n"
        "/help - Yordam\n\n"
        "⚠️ *Eslatma:*\n"
        "Bu bot faqat guruhlarda ishlaydi!\n"
        "Shaxsiy chatda o'ynab bo'lmaydi."
    )
    
    await update.message.reply_text(welcome_text, parse_mode='Markdown')


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Yordam"""
    help_text = (
        "📖 *Yordam*\n\n"
        "🎮 *O'yin Jarayoni:*\n\n"
        "1️⃣ *O'yin Yaratish:*\n"
        "Admin yoki har kim /newgame yozadi\n\n"
        "2️⃣ *Qo'shilish:*\n"
        "Barcha o'yinchilar /join yozadi (min 4, max 20)\n\n"
        "3️⃣ *Boshlash:*\n"
        "Etarli o'yinchi bo'lgach /startgame\n\n"
        "4️⃣ *Kecha:*\n"
        "• Mafia kimnidir tanlaydi (shaxsiy xabarda)\n"
        "• Doktor kimnidir davolaydi\n"
        "• Sherrif kimnidir tekshiradi\n\n"
        "5️⃣ *Kunduz:*\n"
        "• Kecha nima bo'lgani e'lon qilinadi\n"
        "• O'yinchilar muhokama qilishadi\n"
        "• Ovoz berish boshlandi\n"
        "• Eng ko'p ovoz olgan odam chiqadi\n\n"
        "6️⃣ *Yutish:*\n"
        "• Fuqarolar: Barcha mafiya topilsa\n"
        "• Mafia: Fuqarolar soni mafiadan kam bo'lsa\n\n"
        "💡 *Maslahatlar:*\n"
        "• Diqqat bilan kuzating\n"
        "• Mantiqiy fikrlang\n"
        "• Jamoada ishlang\n"
        "• Blef qilishni unutmang!\n\n"
        "📝 Batafsil: /rules"
    )
    
    await update.message.reply_text(help_text, parse_mode='Markdown')


async def rules_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """To'liq qoidalar"""
    rules_text = (
        "📜 *Mafia O'yini Qoidalari*\n\n"
        "🎭 *ROLLAR:*\n\n"
        "🔪 *MAFIA:*\n"
        "• Har kecha kimnidir o'ldiradi\n"
        "• Bir-birini biladi\n"
        "• Gunduz oddiy fuqaro kabi o'ynaydi\n"
        "• Maqsad: Ko'pchilikka aylanish\n\n"
        "💊 *DOKTOR:*\n"
        "• Har kecha kimnidir davolaydi\n"
        "• O'zini ham davolay oladi (faqat 1 marta)\n"
        "• Agar mafia davolangan odamni tanlasa, u o'lmaydi\n"
        "• Maqsad: Fuqarolarni saqlab qolish\n\n"
        "👮 *SHERRIF:*\n"
        "• Har kecha kimnidir tekshiradi\n"
        "• Mafia yoki yo'qligini biladi\n"
        "• Kunduzi bu ma'lumotni aytishi mumkin\n"
        "• Maqsad: Mafiyani topish\n\n"
        "👤 *ODDIY FUQARO:*\n"
        "• Maxsus qobiliyat yo'q\n"
        "• Muhokamada qatnashadi\n"
        "• Ovoz beradi\n"
        "• Maqsad: Mantiq orqali mafiyani topish\n\n"
        "⏰ *O'YIN BOSQICHLARI:*\n\n"
        "🌙 *KECHA:*\n"
        "• Barcha o'yinchilar uxlaydi (jim)\n"
        "• Mafia uyg'onadi va kimnidir tanlaydi\n"
        "• Doktor uyg'onadi va kimnidir davolaydi\n"
        "• Sherrif uyg'onadi va kimnidir tekshiradi\n\n"
        "☀️ *KUNDUZ:*\n"
        "• Barcha uyg'onadi\n"
        "• Kecha nima bo'lgani e'lon qilinadi\n"
        "• 2-3 daqiqa muhokama\n"
        "• Ovoz berish\n"
        "• Eng ko'p ovoz olgan o'yinchi chiqadi\n\n"
        "🏆 *YUTISH SHARTLARI:*\n\n"
        "✅ *Fuqarolar yutadi:*\n"
        "Barcha mafia topilsa va chiqarilsa\n\n"
        "❌ *Mafia yutadi:*\n"
        "Mafia soni fuqarolar soniga teng yoki ko'p bo'lsa\n\n"
        "⚖️ *O'YIN QOIDALARI:*\n\n"
        "1. Minimum 4, maksimum 20 o'yinchi\n"
        "2. Kechasi jim bo'lish kerak\n"
        "3. O'lgan o'yinchilar gapira olmaydi\n"
        "4. Meta-gaming taqiqlangan\n"
        "5. Bot buyruqlari faqat guruhlarda ishlaydi\n\n"
        "💡 *STRATEGIYA:*\n\n"
        "Fuqarolar uchun:\n"
        "• Kimning xatti-harakati shubhali?\n"
        "• Kim g'alati ovoz berdi?\n"
        "• Sherrif ma'lumotiga ishoning\n\n"
        "Mafia uchun:\n"
        "• Yaxshi blef qiling\n"
        "• Muhim rollarni toping\n"
        "• Fuqarolar orasida nizo yarating\n\n"
        "Omad! 🎲"
    )
    
    await update.message.reply_text(rules_text, parse_mode='Markdown')


async def new_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Yangi o'yin yaratish"""
    chat_id = update.effective_chat.id
    user_name = update.effective_user.first_name
    
    # Guruhda ekanini tekshirish
    if update.effective_chat.type == 'private':
        await update.message.reply_text(
            "❌ Bu buyruq faqat guruhlarda ishlaydi!\n"
            "Guruhga qo'shing va u yerda o'ynang."
        )
        return
    
    # Mavjud o'yin bormi?
    if chat_id in games:
        await update.message.reply_text(
            "⚠️ Bu guruhda o'yin allaqachon bor!\n\n"
            "/join - Qo'shilish\n"
            "/players - O'yinchilar\n"
            "/cancelgame - Bekor qilish"
        )
        return
    
    # Yangi o'yin yaratish
    games[chat_id] = MafiaGame(chat_id)
    
    await update.message.reply_text(
        f"🎲 *Yangi Mafia O'yini Yaratildi!*\n\n"
        f"📝 Yaratuvchi: {user_name}\n\n"
        f"O'yinga qo'shilish uchun /join buyrug'ini yuboring!\n\n"
        f"*Minimum:* 4 o'yinchi\n"
        f"*Maksimum:* 20 o'yinchi\n\n"
        f"Etarli o'yinchi bo'lgach /startgame bilan boshlang!",
        parse_mode='Markdown'
    )


async def join_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """O'yinga qo'shilish"""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    user_name = update.effective_user.first_name
    
    # O'yin bormi?
    if chat_id not in games:
        await update.message.reply_text(
            "❌ Bu guruhda o'yin yo'q!\n"
            "/newgame bilan yangi o'yin yarating."
        )
        return
    
    game = games[chat_id]
    
    # O'yin allaqachon boshlanganmi?
    if game.stage != 'waiting':
        await update.message.reply_text("❌ O'yin allaqachon boshlangan!")
        return
    
    # Maksimal o'yinchilar
    if len(game.players) >= 20:
        await update.message.reply_text("❌ O'yin to'lgan! (Max 20 o'yinchi)")
        return
    
    # Qo'shish
    if game.add_player(user_id, user_name):
        keyboard = [
            [InlineKeyboardButton("✅ O'yinchillar ro'yxati", callback_data='show_players')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            f"✅ {user_name} o'yinga qo'shildi!\n\n"
            f"👥 Jami o'yinchilar: {len(game.players)}/20\n"
            f"📌 Boshlash uchun minimum: 4 o'yinchi\n\n"
            f"Boshqalar ham /join yozib qo'shilsin!",
            reply_markup=reply_markup
        )
    else:
        await update.message.reply_text("⚠️ Siz allaqachon o'yindasiz!")


async def leave_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """O'yindan chiqish"""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    user_name = update.effective_user.first_name
    
    if chat_id not in games:
        await update.message.reply_text("❌ Bu guruhda o'yin yo'q!")
        return
    
    game = games[chat_id]
    
    if game.stage != 'waiting':
        await update.message.reply_text("❌ O'yin boshlangan, chiqib bo'lmaydi!")
        return
    
    if game.remove_player(user_id):
        await update.message.reply_text(
            f"👋 {user_name} o'yindan chiqdi.\n"
            f"👥 Qolgan o'yinchilar: {len(game.players)}"
        )
    else:
        await update.message.reply_text("⚠️ Siz o'yinda emassiz!")


async def show_players(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """O'yinchilar ro'yxatini ko'rsatish"""
    chat_id = update.effective_chat.id
    
    if chat_id not in games:
        await update.message.reply_text("❌ Bu guruhda o'yin yo'q!")
        return
    
    game = games[chat_id]
    
    if len(game.players) == 0:
        await update.message.reply_text("📝 Hali hech kim qo'shilmagan!")
        return
    
    players_list = "👥 *O'yinchilar ro'yxati:*\n\n"
    for i, (uid, player) in enumerate(game.players.items(), 1):
        status = "✅" if player['alive'] else "💀"
        players_list += f"{i}. {status} {player['name']}\n"
    
    players_list += f"\n*Jami:* {len(game.players)} o'yinchi"
    
    if game.stage == 'waiting':
        players_list += f"\n*Status:* Kutilmoqda..."
        if len(game.players) >= 4:
            players_list += "\n\n✅ Boshlash mumkin: /startgame"
        else:
            players_list += f"\n\n⏳ Yana {4 - len(game.players)} o'yinchi kerak"
    
    await update.message.reply_text(players_list, parse_mode='Markdown')


async def start_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """O'yinni boshlash"""
    chat_id = update.effective_chat.id
    
    if chat_id not in games:
        await update.message.reply_text("❌ Bu guruhda o'yin yo'q! /newgame yarating.")
        return
    
    game = games[chat_id]
    
    if game.stage != 'waiting':
        await update.message.reply_text("❌ O'yin allaqachon boshlangan!")
        return
    
    if len(game.players) < 4:
        await update.message.reply_text(
            f"❌ Kamida 4 o'yinchi kerak!\n"
            f"Hozir: {len(game.players)} o'yinchi"
        )
        return
    
    # Rollarni tarqatish
    if not game.assign_roles():
        await update.message.reply_text("❌ Xatolik yuz berdi!")
        return
    
    game.stage = 'night'
    game.day_number = 1
    
    # Guruhga e'lon
    mafia_count = sum(1 for p in game.players.values() if p['role'] == 'mafia')
    
    await update.message.reply_text(
        f"🎮 *O'YIN BOSHLANDI!*\n\n"
        f"👥 O'yinchilar: {len(game.players)}\n"
        f"🔪 Mafia: {mafia_count}\n"
        f"💊 Doktor: 1\n"
        f"👮 Sherrif: 1\n"
        f"👤 Fuqarolar: {len(game.players) - mafia_count - 2}\n\n"
        f"🌙 *1-KECHA BOSHLANDI*\n\n"
        f"Barcha o'yinchilar uxlashdi...\n"
        f"Rollar shaxsiy xabarda yuborildi!\n\n"
        f"Kecha harakatlari uchun shaxsiy xabarlarga qarang! 👁️",
        parse_mode='Markdown'
    )
    
    # Har bir o'yinchiga shaxsiy xabar
    for user_id, player in game.players.items():
        role = player['role']
        role_name = ROLES[role]
        
        role_info = f"🎭 *SIZNING ROLINGIZ:* {role_name}\n\n"
        
        if role == 'mafia':
            # Mafiaga boshqa mafiyalarni ko'rsatish
            other_mafia = [p['name'] for uid, p in game.players.items() 
                          if p['role'] == 'mafia' and uid != user_id]
            
            role_info += (
                f"🔪 *SIZ MAFIYASIZ!*\n\n"
                f"*Vazifangiz:*\n"
                f"Har kecha kimnidir o'ldiring va fuqarolar sonini kamay tiring!\n\n"
            )
            
            if other_mafia:
                role_info += f"*Jamoangiz:*\n"
                for m in other_mafia:
                    role_info += f"• {m}\n"
            
            role_info += (
                f"\n*Maqsad:*\n"
                f"Fuqarolar sonini kamaytirib, ko'pchilikka aylanish!\n\n"
                f"🌙 Kecha harakatingiz uchun pastdagi tugmalardan foydalaning."
            )
            
        elif role == 'doctor':
            role_info += (
                f"💊 *SIZ DOKTORSIZ!*\n\n"
                f"*Vazifangiz:*\n"
                f"Har kecha kimnidir davolang va uni o'limdan saqlang!\n\n"
                f"*Qoidalar:*\n"
                f"• Mafia tanlagan odamni davolasangiz, u o'lmaydi\n"
                f"• O'zingizni faqat 1 marta davolay olasiz\n\n"
                f"*Maqsad:*\n"
                f"Fuqarolarni saqlab qolish va mafiyani topishga yordam berish!\n\n"
                f"🌙 Kecha harakatingiz uchun pastdagi tugmalardan foydalaning."
            )
            
        elif role == 'sheriff':
            role_info += (
                f"👮 *SIZ SHERRIFSIZ!*\n\n"
                f"*Vazifangiz:*\n"
                f"Har kecha kimnidir tekshiring va uning mafia yoki yo'qligini bilib oling!\n\n"
                f"*Qoidalar:*\n"
                f"• Tekshirgan ma'lumotingizni kunduzi aytishingiz mumkin\n"
                f"• Lekin ehtiyot bo'ling, mafia sizni topishi mumkin!\n\n"
                f"*Maqsad:*\n"
                f"Mafiyani topish va fuqarolarni yo'naltirish!\n\n"
                f"🌙 Kecha harakatingiz uchun pastdagi tugmalardan foydalaning."
            )
            
        else:  # civilian
            role_info += (
                f"👤 *SIZ ODDIY FUQAROSIZ!*\n\n"
                f"*Vazifangiz:*\n"
                f"Muhokamada qatnashish va mantiqiy fikrlash orqali mafiyani topish!\n\n"
                f"*Qoidalar:*\n"
                f"• Maxsus qobiliyatingiz yo'q\n"
                f"• Lekin sizning ovozingiz muhim!\n"
                f"• Shubhali odamlarni kuzating\n\n"
                f"*Maqsad:*\n"
                f"Boshqa fuqarolar bilan hamkorlikda mafiyani topish!\n\n"
                f"🌙 Kecha uxlaysiz, kunduz faol bo'lasiz!"
            )
        
        try:
            # Agar mafia, doktor yoki sherrif bo'lsa, tugmalar ko'rsatish
            if role in ['mafia', 'doctor', 'sheriff']:
                # Harakatlar tugmalari
                keyboard = []
                for uid, p in game.players.items():
                    if uid != user_id or role == 'doctor':  # Doktor o'zini ham tanlashi mumkin
                        keyboard.append([InlineKeyboardButton(
                            p['name'],
                            callback_data=f"night_{role}_{uid}"
                        )])
                
                reply_markup = InlineKeyboardMarkup(keyboard)
                await context.bot.send_message(
                    chat_id=user_id,
                    text=role_info,
                    parse_mode='Markdown',
                    reply_markup=reply_markup
                )
            else:
                await context.bot.send_message(
                    chat_id=user_id,
                    text=role_info,
                    parse_mode='Markdown'
                )
        except Exception as e:
            logger.error(f"Xabar yuborishda xato: {e}")
            await update.message.reply_text(
                f"⚠️ {player['name']} ga shaxsiy xabar yuborib bo'lmadi!\n"
                f"Bot bilan shaxsiy chat boshlash kerak: @{context.bot.username}"
            )


async def cancel_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """O'yinni bekor qilish"""
    chat_id = update.effective_chat.id
    
    if chat_id not in games:
        await update.message.reply_text("❌ Bu guruhda o'yin yo'q!")
        return
    
    del games[chat_id]
    
    await update.message.reply_text(
        "❌ *O'yin bekor qilindi!*\n\n"
        "Yangi o'yin boshlash: /newgame",
        parse_mode='Markdown'
    )


async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Tugmalar bosilganda"""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    
    if data == 'show_players':
        # O'yinchilar ro'yxatini ko'rsatish (inline)
        chat_id = query.message.chat_id
        
        # Bu yerda guruh chat_id ni olish murakkab, shuning uchun faqat javob beramiz
        await query.answer("O'yinchilar ro'yxati uchun guruhda /players yozing!")
    
    elif data.startswith('night_'):
        # Kecha harakatlari
        parts = data.split('_')
        role = parts[1]
        target_id = int(parts[2])
        
        # O'yinni topish (shaxsiy chatda)
        user_id = query.from_user.id
        
        # Qaysi guruh o'yinida ekanini topish
        game = None
        chat_id = None
        for cid, g in games.items():
            if user_id in g.players:
                game = g
                chat_id = cid
                break
        
        if not game:
            await query.message.edit_text("❌ O'yin topilmadi!")
            return
        
        # Harakat saqlash
        if role not in game.night_actions:
            game.night_actions[role] = []
        
        game.night_actions[role].append(target_id)
        
        target_name = game.players[target_id]['name']
        
        action_text = {
            'mafia': f"✅ Siz {target_name} ni o'ldirishni tanladingiz!",
            'doctor': f"✅ Siz {target_name} ni davolashni tanladingiz!",
            'sheriff': f"✅ Siz {target_name} ni tekshirmoqdasiz..."
        }
        
        await query.message.edit_text(
            f"{action_text[role]}\n\n"
            f"Boshqa o'yinchilar ham tanlov qilishini kuting...",
            parse_mode='Markdown'
        )
        
        # Barcha rollar tanlov qilganmi?
        # (Bu qismni to'ldirish kerak - avtomatik kunduzga o'tish)


def main():
    """Botni ishga tushirish"""
    print("="*60)
    print("🎲 Mafia O'yini Bot")
    print("="*60)
    
    TOKEN = "8447895423:AAF_WHLkPL-lxZiskXQWtHf-IuLHQFxXVbg"
    

    
    print("✅ Bot sozlanmoqda...")
    
    application = Application.builder().token(TOKEN).build()
    
    # Handlerlar
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("rules", rules_command))
    application.add_handler(CommandHandler("newgame", new_game))
    application.add_handler(CommandHandler("join", join_game))
    application.add_handler(CommandHandler("leave", leave_game))
    application.add_handler(CommandHandler("players", show_players))
    application.add_handler(CommandHandler("startgame", start_game))
    application.add_handler(CommandHandler("cancelgame", cancel_game))
    application.add_handler(CallbackQueryHandler(button_callback))
    
    print("="*60)
    print("🚀 Bot ishga tushdi!")
    print("📱 Guruhga qo'shing va /newgame yozing!")
    print("="*60)
    
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()
