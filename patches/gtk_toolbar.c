/*
 * GTK 3 toolbar patch snippet for Textadept
 *
 * 1. Replace `LUA_STATE` with the frontend's global `lua_State *` variable
 *    (commonly `lua` or `L`).
 * 2. Place these helper functions near the top of the GTK frontend source file
 *    after Lua and GTK headers are included.
 * 3. In window setup (where `menubar` is packed into the top-level `vbox`),
 *    hide the menu bar and pack `create_button_toolbar()` before the editor:
 *
 *      gtk_widget_set_no_show_all(menubar, TRUE);
 *      gtk_widget_hide(menubar);
 *      gtk_box_pack_start(GTK_BOX(vbox), create_button_toolbar(), FALSE, FALSE, 0);
 */

static void on_toolbar_clicked(GtkButton *btn, gpointer data) {
  (void)btn;
  const char *action = (const char *)data;
  lua_getglobal(LUA_STATE, "toolbar_action");
  if (lua_isfunction(LUA_STATE, -1)) {
    lua_pushstring(LUA_STATE, action);
    if (lua_pcall(LUA_STATE, 1, 0, 0) != LUA_OK) {
      fprintf(stderr, "toolbar error: %s\n", lua_tostring(LUA_STATE, -1));
      lua_pop(LUA_STATE, 1);
    }
  } else {
    lua_pop(LUA_STATE, 1);
  }
}

static GtkWidget *create_button_toolbar(void) {
  GtkWidget *bar = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 4);
  const struct { const char *label; const char *id; } buttons[] = {
    {"Cut",              "cut"},
    {"Copy",             "copy"},
    {"Paste",            "paste"},
    {"Select All",       "select_all"},
    {"Invert Selection", "invert_selection"},
  };
  for (size_t i = 0; i < sizeof(buttons) / sizeof(buttons[0]); i++) {
    GtkWidget *btn = gtk_button_new_with_label(buttons[i].label);
    gtk_widget_set_can_focus(btn, FALSE); /* keep keyboard focus in Scintilla */
    g_signal_connect(btn, "clicked",
                     G_CALLBACK(on_toolbar_clicked), (gpointer)buttons[i].id);
    gtk_box_pack_start(GTK_BOX(bar), btn, FALSE, FALSE, 0);
  }
  gtk_widget_show_all(bar);
  return bar;
}
