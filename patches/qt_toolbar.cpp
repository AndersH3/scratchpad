/*
 * Qt 5/6 toolbar patch snippet for Textadept
 *
 * 1. Ensure <QPushButton> and <QToolBar> (or <QHBoxLayout> for a plain QWidget)
 *    are included, along with Lua C headers (wrapped in extern "C" if needed).
 * 2. Replace `LUA_STATE` with the frontend's global `lua_State *` variable
 *    (commonly `lua` or `L`).
 * 3. Place this inside the main window constructor right after the menu bar
 *    is created.
 *
 *    Note: If the window is a plain QWidget with a QVBoxLayout instead of a
 *    QMainWindow, hide the QMenuBar* directly (`menubar->hide();`), pack the
 *    5 QPushButton widgets into a QHBoxLayout inside a QWidget, and call
 *    `layout->insertWidget(0, barWidget);`.
 */

menuBar()->hide();

auto *toolbar = addToolBar("Actions");
toolbar->setMovable(false);
const struct { const char *label; const char *id; } buttons[] = {
  {"Cut",              "cut"},
  {"Copy",             "copy"},
  {"Paste",            "paste"},
  {"Select All",       "select_all"},
  {"Invert Selection", "invert_selection"},
};
for (const auto &b : buttons) {
  auto *btn = new QPushButton(b.label, toolbar);
  btn->setFocusPolicy(Qt::NoFocus); // keep keyboard focus in Scintilla
  const char *id = b.id;
  connect(btn, &QPushButton::clicked, this, [id]() {
    lua_getglobal(LUA_STATE, "toolbar_action");
    if (lua_isfunction(LUA_STATE, -1)) {
      lua_pushstring(LUA_STATE, id);
      if (lua_pcall(LUA_STATE, 1, 0, 0) != LUA_OK) {
        fprintf(stderr, "toolbar error: %s\n", lua_tostring(LUA_STATE, -1));
        lua_pop(LUA_STATE, 1);
      }
    } else {
      lua_pop(LUA_STATE, 1);
    }
  });
  toolbar->addWidget(btn);
}
