// SPDX-License-Identifier: GPL-3.0-or-later
// Material 3 for Qt5 applications. Plasma asks every application for the style "Union", which exists for Qt6 only;
// this plugin answers to that name in Qt5. It is Breeze with the visible parts redrawn. Shapes and colour mixes
// mirror union/material-3/contents/css.
#include <KColorScheme>
#include <QApplication>
#include <QPainter>
#include <QPainterPath>
#include <QProgressBar>
#include <QProxyStyle>
#include <QStyleOption>
#include <QStylePlugin>
#include <QTabBar>

namespace
{
QColor mix(const QColor &a, const QColor &b, qreal t)
{
    return QColor::fromRgbF(a.redF() + (b.redF() - a.redF()) * t, a.greenF() + (b.greenF() - a.greenF()) * t, a.blueF() + (b.blueF() - a.blueF()) * t);
}

QColor alpha(QColor c, qreal a)
{
    c.setAlphaF(a);
    return c;
}

// The accent is not in QPalette. Reading it is slow, so only again when the application's colours change.
QColor focusColour()
{
    static qint64 key = -1;
    static QColor colour;
    if (key != qApp->palette().cacheKey()) {
        key = qApp->palette().cacheKey();
        colour = KColorScheme(QPalette::Active, KColorScheme::Window).decoration(KColorScheme::FocusColor).color();
    }
    return colour;
}

// The tokens of tokens.css
struct Tokens {
    QColor window, text, primary, onPrimary;
    explicit Tokens(const QPalette &p)
        : window(p.color(QPalette::Active, QPalette::Window))
        , text(p.color(QPalette::Active, QPalette::WindowText))
        , primary(mix(focusColour(), text, .25))
        , onPrimary(p.color(QPalette::Active, QPalette::Base))
    {
    }
    QColor tonal(qreal t = .28) const { return mix(window, primary, t); }
    QColor outline() const { return mix(window, text, .55); }
    QColor outlineVariant() const { return mix(window, text, .16); }
    QColor disabled() const { return mix(window, text, .10); }
};

struct Look {
    bool enabled, hover, down, on, focus;
    explicit Look(const QStyleOption *o)
        : enabled(o->state & QStyle::State_Enabled)
        , hover(enabled && o->state & QStyle::State_MouseOver)
        , down(enabled && o->state & QStyle::State_Sunken)
        , on(o->state & QStyle::State_On)
        , focus(enabled && o->state & QStyle::State_HasFocus && o->state & QStyle::State_KeyboardFocusChange)
    {
    }
};

void box(QPainter *p, QRectF r, qreal radius, const QColor &fill, const QColor &line = {}, qreal width = 0)
{
    p->save();
    p->setRenderHint(QPainter::Antialiasing);
    p->setPen(width ? QPen(line, width) : QPen(Qt::NoPen));
    p->setBrush(fill.isValid() ? QBrush(fill) : QBrush(Qt::NoBrush));
    r.adjust(width / 2, width / 2, -width / 2, -width / 2);
    radius = qMin(radius - width / 2, qMin(r.width(), r.height()) / 2);
    p->drawRoundedRect(r, radius, radius);
    p->restore();
}

QRectF centred(const QRectF &r, qreal w, qreal h)
{
    return {r.x() + (r.width() - w) / 2, r.y() + (r.height() - h) / 2, w, h};
}

void button(QPainter *p, const QStyleOption *o, qreal radius, bool flat)
{
    const Tokens t(o->palette);
    const Look s(o);
    QColor fill;
    if (flat)
        fill = !s.enabled ? QColor() : s.down ? alpha(t.primary, .26) : s.on ? t.tonal() : s.hover ? alpha(t.primary, .12) : QColor();
    else
        fill = !s.enabled ? t.disabled() : s.down ? t.tonal(.50) : s.on ? t.primary : t.tonal(s.hover ? .38 : .28);
    box(p, o->rect, radius, fill, t.primary, s.focus ? 2 : 0);
}

void field(QPainter *p, const QStyleOption *o)
{
    const Tokens t(o->palette);
    const Look s(o);
    const bool focus = s.enabled && o->state & QStyle::State_HasFocus;
    box(p, o->rect, 8, o->palette.color(QPalette::Base), !s.enabled ? t.outlineVariant() : focus ? t.primary : s.hover ? t.text : t.outline(), focus ? 2 : 1);
}

void indicator(QPainter *p, const QStyleOption *o, const QRectF &rect, bool radio)
{
    const Tokens t(o->palette);
    const Look s(o);
    const bool partial = o->state & QStyle::State_NoChange, set = s.on || partial;
    const QColor line = !s.enabled ? t.outlineVariant() : set || s.hover ? t.primary : t.outline();
    const QRectF r = centred(rect, 18, 18);
    if (s.focus)
        box(p, r.adjusted(-3, -3, 3, 3), radio ? 12 : 6, alpha(t.primary, .26));
    box(p, r, radio ? 9 : 3, set && !radio ? line : QColor(), line, 2);
    if (!set)
        return;
    if (radio) {
        box(p, centred(r, 10, 10), 5, line);
    } else if (partial) {
        box(p, centred(r, 10, 2), 1, t.onPrimary);
    } else {
        p->save();
        p->setRenderHint(QPainter::Antialiasing);
        p->setPen(QPen(t.onPrimary, 2));
        const QPointF a = r.topLeft(), tick[] = {a + QPointF(4, 9.2), a + QPointF(7.4, 12.6), a + QPointF(14, 6)};
        p->drawPolyline(tick, 3);
        p->restore();
    }
}

// Breeze picks one of several roles for text by state; here it is always the same colour.
template<class Option> Option recoloured(const Option *o, const QColor &c)
{
    Option copy(*o);
    for (auto role : {QPalette::WindowText, QPalette::ButtonText, QPalette::Text, QPalette::HighlightedText})
        copy.palette.setColor(QPalette::All, role, c);
    copy.state &= ~QStyle::State_HasFocus; // the button itself shows it
    return copy;
}
}

class Material3Style : public QProxyStyle
{
    Q_OBJECT
public:
    Material3Style()
        : QProxyStyle(QStringLiteral("breeze"))
    {
    }

    void drawPrimitive(PrimitiveElement e, const QStyleOption *o, QPainter *p, const QWidget *w) const override
    {
        const Tokens t(o->palette);
        switch (e) {
        case PE_PanelButtonCommand: {
            const auto b = qstyleoption_cast<const QStyleOptionButton *>(o);
            return button(p, o, 16, b && b->features & QStyleOptionButton::Flat);
        }
        case PE_PanelButtonTool:
            return button(p, o, 16, o->state & State_AutoRaise);
        case PE_FrameLineEdit:
            return field(p, o);
        case PE_PanelLineEdit: {
            const auto f = qstyleoption_cast<const QStyleOptionFrame *>(o);
            if (f && f->lineWidth > 0)
                return field(p, o);
            break;
        }
        case PE_IndicatorCheckBox:
        case PE_IndicatorItemViewItemCheck:
            return indicator(p, o, o->rect, false);
        case PE_IndicatorRadioButton:
            return indicator(p, o, o->rect, true);
        case PE_FrameGroupBox:
        case PE_FrameTabWidget:
            return box(p, o->rect, 12, {}, t.outlineVariant(), 1);
        case PE_FrameTabBarBase:
            return;
        case PE_PanelItemViewItem: {
            const auto i = qstyleoption_cast<const QStyleOptionViewItem *>(o);
            const bool selected = o->state & State_Selected;
            if (!i)
                break;
            if (i->backgroundBrush.style() != Qt::NoBrush)
                p->fillRect(o->rect, i->backgroundBrush);
            if (!(o->state & State_Enabled) || !(selected || o->state & State_MouseOver))
                return;
            // A row is painted cell by cell: round only its ends, by drawing past the others.
            const auto pos = i->viewItemPosition;
            const bool first = pos != QStyleOptionViewItem::End && pos != QStyleOptionViewItem::Middle;
            const bool last = pos != QStyleOptionViewItem::Beginning && pos != QStyleOptionViewItem::Middle;
            const bool rtl = o->direction == Qt::RightToLeft;
            const QRectF r = QRectF(o->rect).adjusted((rtl ? last : first) ? 2 : -16, 1, (rtl ? first : last) ? -2 : 16, -1);
            p->save();
            p->setClipRect(o->rect, Qt::IntersectClip);
            box(p, r, 8, selected ? t.tonal() : alpha(t.primary, .12));
            p->restore();
            return;
        }
        default:
            break;
        }
        QProxyStyle::drawPrimitive(e, o, p, w);
    }

    void drawControl(ControlElement e, const QStyleOption *o, QPainter *p, const QWidget *w) const override
    {
        const Tokens t(o->palette);
        const Look s(o);
        switch (e) {
        case CE_PushButtonBevel:
            return proxy()->drawPrimitive(PE_PanelButtonCommand, o, p, w);
        case CE_PushButtonLabel:
            if (const auto b = qstyleoption_cast<const QStyleOptionButton *>(o); b && s.enabled) {
                const bool filled = s.on && !s.down && !(b->features & QStyleOptionButton::Flat);
                const auto copy = recoloured(b, filled ? t.onPrimary : t.text);
                return QProxyStyle::drawControl(e, &copy, p, w);
            }
            break;
        case CE_ComboBoxLabel:
            if (const auto c = qstyleoption_cast<const QStyleOptionComboBox *>(o); c && s.enabled) {
                auto copy = recoloured(c, t.text);
                const int width = proxy()->subControlRect(CC_ComboBox, c, SC_ComboBoxEditField, w).width() - comboIcon(c) - 2;
                copy.currentText = c->fontMetrics.elidedText(c->currentText, Qt::ElideRight, width);
                return QProxyStyle::drawControl(e, &copy, p, w);
            }
            break;
        case CE_CheckBoxLabel:
        case CE_RadioButtonLabel:
            if (const auto b = qstyleoption_cast<const QStyleOptionButton *>(o)) {
                QStyleOptionButton copy(*b);
                copy.state &= ~State_HasFocus;
                return QProxyStyle::drawControl(e, &copy, p, w);
            }
            break;
        case CE_ItemViewItem:
            if (const auto i = qstyleoption_cast<const QStyleOptionViewItem *>(o)) {
                QStyleOptionViewItem copy(*i);
                copy.palette.setColor(QPalette::HighlightedText, i->palette.color(QPalette::Active, QPalette::Text));
                copy.state &= ~State_HasFocus;
                return QProxyStyle::drawControl(e, &copy, p, w);
            }
            break;
        case CE_MenuBarItem:
        case CE_MenuItem:
            if (const auto m = qstyleoption_cast<const QStyleOptionMenuItem *>(o); m && m->menuItemType != QStyleOptionMenuItem::Separator) {
                QStyleOptionMenuItem copy(*m);
                copy.state &= ~(State_Selected | State_Sunken);
                // A menu bar item is also "selected" while the pointer is elsewhere; only its pressed state opens a menu.
                if (s.enabled && o->state & State_Selected)
                    box(p, o->rect, 8, s.down ? t.tonal(.50) : alpha(t.primary, .26));
                if (e == CE_MenuItem && m->checkType != QStyleOptionMenuItem::NotCheckable) {
                    QStyleOptionButton check; // same place as Breeze's own
                    check.palette = m->palette;
                    check.state = (m->state & State_Enabled) | (m->checked ? State_On : State_Off);
                    const QRect r(m->rect.left() + 4, m->rect.top(), 20, m->rect.height());
                    indicator(p, &check, visualRect(m->direction, m->rect, r), m->checkType == QStyleOptionMenuItem::Exclusive);
                    copy.checkType = QStyleOptionMenuItem::NotCheckable;
                }
                return QProxyStyle::drawControl(e, &copy, p, w);
            }
            break;
        case CE_ProgressBar: {
            const auto b = qstyleoption_cast<const QStyleOptionProgressBar *>(o);
            if (!b || b->minimum == b->maximum) // ponytail: Breeze's moving stripes while the amount is unknown
                break;
            const auto bar = qobject_cast<const QProgressBar *>(w);
            const bool vertical = bar && bar->orientation() == Qt::Vertical;
            QRectF r = subElementRect(SE_ProgressBarGroove, o, w);
            r = vertical ? centred(r, 4, r.height()) : centred(r, r.width(), 4);
            box(p, r, 2, t.tonal());
            const qreal part = qBound(0., (b->progress - double(b->minimum)) / (double(b->maximum) - b->minimum), 1.);
            if (vertical)
                b->invertedAppearance ? r.setHeight(r.height() * part) : r.setTop(r.bottom() - r.height() * part);
            else if ((b->direction == Qt::RightToLeft) != b->invertedAppearance)
                r.setLeft(r.right() - r.width() * part);
            else
                r.setWidth(r.width() * part);
            if (part > 0)
                box(p, r, 2, s.enabled ? t.primary : t.outlineVariant());
            if (b->textVisible && !vertical) { // the only place where some applications show their result
                QStyleOptionProgressBar copy(*b);
                copy.rect = subElementRect(SE_ProgressBarLabel, o, w);
                QProxyStyle::drawControl(CE_ProgressBarLabel, &copy, p, w);
            }
            return;
        }
        case CE_ScrollBarSlider: {
            const auto b = qstyleoption_cast<const QStyleOptionSlider *>(o);
            const bool over = s.hover || s.down;
            const qreal size = over ? 8 : 4;
            const QRectF r = o->rect;
            const bool vertical = b ? b->orientation == Qt::Vertical : r.height() > r.width();
            return box(p, vertical ? centred(r, size, r.height() - 2) : centred(r, r.width() - 2, size), 4,
                       s.down ? t.primary : over ? t.outline() : t.outlineVariant());
        }
        case CE_TabBarTabShape:
            if (const auto tab = qstyleoption_cast<const QStyleOptionTab *>(o)) {
                const bool selected = o->state & State_Selected;
                if (!selected && s.hover)
                    p->fillRect(o->rect, alpha(t.primary, .12));
                const int width = selected ? 3 : 1;
                QRect line = o->rect;
                switch (tab->shape) {
                case QTabBar::RoundedNorth: case QTabBar::TriangularNorth: line.setTop(line.bottom() + 1 - width); break;
                case QTabBar::RoundedSouth: case QTabBar::TriangularSouth: line.setHeight(width); break;
                case QTabBar::RoundedWest: case QTabBar::TriangularWest: line.setLeft(line.right() + 1 - width); break;
                case QTabBar::RoundedEast: case QTabBar::TriangularEast: line.setWidth(width); break;
                }
                p->fillRect(line, selected ? s.enabled ? t.primary : t.outline() : t.outlineVariant());
                return;
            }
            break;
        case CE_TabBarTabLabel:
            if (const auto tab = qstyleoption_cast<const QStyleOptionTab *>(o); tab && s.enabled && o->state & State_Selected) {
                const auto copy = recoloured(tab, t.primary);
                return QProxyStyle::drawControl(e, &copy, p, w);
            }
            break;
        default:
            break;
        }
        QProxyStyle::drawControl(e, o, p, w);
    }

    void drawComplexControl(ComplexControl c, const QStyleOptionComplex *o, QPainter *p, const QWidget *w) const override
    {
        const Tokens t(o->palette);
        const Look s(o);
        switch (c) {
        case CC_ToolButton:
            if (const auto b = qstyleoption_cast<const QStyleOptionToolButton *>(o); b && !(w && qobject_cast<QTabBar *>(w->parentWidget()))) {
                const bool flat = o->state & State_AutoRaise;
                if (flat || o->subControls & SC_ToolButton)
                    button(p, o, 16, flat);
                auto copy = recoloured(b, !s.enabled ? o->palette.color(QPalette::Disabled, QPalette::WindowText) : s.on && !s.down && !flat ? t.onPrimary : t.text);
                copy.state = (copy.state | State_AutoRaise) & ~(State_MouseOver | State_Sunken | State_On); // so that Breeze draws no panel
                return QProxyStyle::drawComplexControl(c, &copy, p, w);
            }
            break;
        case CC_ComboBox:
            if (const auto b = qstyleoption_cast<const QStyleOptionComboBox *>(o)) {
                if (o->subControls & SC_ComboBoxFrame && (b->frame || !b->editable))
                    b->editable ? field(p, o) : button(p, o, b->frame ? 8 : 16, !b->frame);
                QStyleOptionComboBox copy(*b);
                copy.subControls = o->subControls & SC_ComboBoxArrow;
                if (!b->editable) // there the text field would cover it
                    copy.rect.translate(o->direction == Qt::RightToLeft ? comboPadding(b, w) : -comboPadding(b, w), 0);
                copy.state &= ~State_HasFocus;
                return QProxyStyle::drawComplexControl(c, &copy, p, w);
            }
            break;
        case CC_SpinBox:
            if (const auto b = qstyleoption_cast<const QStyleOptionSpinBox *>(o); b && b->frame) {
                field(p, o);
                QStyleOptionSpinBox copy(*b);
                copy.subControls &= ~SC_SpinBoxFrame;
                return QProxyStyle::drawComplexControl(c, &copy, p, w);
            }
            break;
        case CC_GroupBox:
            if (const auto b = qstyleoption_cast<const QStyleOptionGroupBox *>(o); b && o->subControls & SC_GroupBoxFrame) {
                if (!(b->features & QStyleOptionFrame::Flat)) {
                    QRegion around(o->rect); // leave room for a title on the frame's line
                    if (!b->text.isEmpty()) {
                        QRect title = proxy()->subControlRect(c, o, SC_GroupBoxLabel, w);
                        if (o->subControls & SC_GroupBoxCheckBox)
                            title |= proxy()->subControlRect(c, o, SC_GroupBoxCheckBox, w);
                        around -= title;
                    }
                    p->save();
                    p->setClipRegion(around, Qt::IntersectClip);
                    box(p, proxy()->subControlRect(c, o, SC_GroupBoxFrame, w), 12, {}, t.outlineVariant(), 1);
                    p->restore();
                }
                QStyleOptionGroupBox copy(*b);
                copy.subControls &= ~SC_GroupBoxFrame;
                if (o->subControls & SC_GroupBoxCheckBox) { // without its own box, Breeze would centre the title over this one
                    indicator(p, o, proxy()->subControlRect(c, o, SC_GroupBoxCheckBox, w), false);
                    proxy()->drawItemText(p, proxy()->subControlRect(c, o, SC_GroupBoxLabel, w), Qt::AlignCenter | Qt::TextShowMnemonic, o->palette, s.enabled, b->text, QPalette::WindowText);
                    return;
                }
                return QProxyStyle::drawComplexControl(c, &copy, p, w);
            }
            break;
        case CC_ScrollBar: // without Breeze's line beside it
            if (const auto b = qstyleoption_cast<const QStyleOptionSlider *>(o)) {
                QStyleOptionSlider copy(*b);
                copy.rect = subControlRect(c, o, SC_ScrollBarSlider, w);
                return proxy()->drawControl(CE_ScrollBarSlider, &copy, p, w);
            }
            break;
        case CC_Slider:
            if (const auto b = qstyleoption_cast<const QStyleOptionSlider *>(o))
                return drawSlider(b, t, s, p, w);
            break;
        default:
            break;
        }
        QProxyStyle::drawComplexControl(c, o, p, w);
    }

    QRect subControlRect(ComplexControl c, const QStyleOptionComplex *o, SubControl sc, const QWidget *w) const override
    {
        if (const auto b = qstyleoption_cast<const QStyleOptionComboBox *>(o); b && c == CC_ComboBox) {
            QRect r = QProxyStyle::subControlRect(c, o, sc, w);
            if (sc == SC_ComboBoxEditField && !b->editable) {
                const int pad = comboPadding(b, w);
                r.adjust(pad, 0, -pad, 0);
            }
            return r;
        }
        const auto b = qstyleoption_cast<const QStyleOptionSlider *>(o);
        if (c != CC_Slider || !b || (sc != SC_SliderGroove && sc != SC_SliderHandle))
            return QProxyStyle::subControlRect(c, o, sc, w);
        // Breeze's handle is round, this one is a 6 px bar
        const bool horizontal = b->orientation == Qt::Horizontal;
        QRect r = o->rect;
        const int ticks = b->tickPosition == QSlider::NoTicks ? 0 : 8;
        const int before = b->tickPosition & QSlider::TicksAbove ? ticks : 0, after = b->tickPosition & QSlider::TicksBelow ? ticks : 0;
        horizontal ? r.adjust(0, before, 0, -after) : r.adjust(before, 0, -after, 0);
        r = centred(r, horizontal ? r.width() : qMin(28, r.width()), horizontal ? qMin(28, r.height()) : r.height()).toRect();
        if (sc == SC_SliderGroove)
            return r;
        const int pos = sliderPositionFromValue(b->minimum, b->maximum, b->sliderPosition, (horizontal ? r.width() : r.height()) - 6, b->upsideDown);
        return horizontal ? QRect(r.x() + pos, r.y(), 6, r.height()) : QRect(r.x(), r.y() + pos, r.width(), 6);
    }

    QRect subElementRect(SubElement e, const QStyleOption *o, const QWidget *w) const override
    {
        QRect r = QProxyStyle::subElementRect(e, o, w);
        // 2 px more between indicator and label
        if (e == SE_CheckBoxContents || e == SE_RadioButtonContents)
            o->direction == Qt::RightToLeft ? r.setRight(r.right() - 2) : r.setLeft(r.left() + 2);
        // Breeze sometimes leaves the text of a row 1 px short, which cuts it off
        if (e == SE_ItemViewItemText)
            if (const auto i = qstyleoption_cast<const QStyleOptionViewItem *>(o); i && i->decorationPosition == QStyleOptionViewItem::Left) {
                const bool plain = i->icon.isNull() && !(i->features & QStyleOptionViewItem::HasCheckIndicator);
                const int start = plain ? 6 : 0;
                o->direction == Qt::RightToLeft ? r.setCoords(o->rect.left() + 2, r.top(), r.right() - start, r.bottom())
                                                : r.setCoords(r.left() + start, r.top(), o->rect.right() - 2, r.bottom());
            }
        return r;
    }

    int pixelMetric(PixelMetric m, const QStyleOption *o, const QWidget *w) const override
    {
        switch (m) {
        case PM_SliderThickness:
        case PM_SliderControlThickness:
            return 28;
        case PM_SliderLength:
            return 6;
        default:
            return QProxyStyle::pixelMetric(m, o, w);
        }
    }

    QSize sizeFromContents(ContentsType c, const QStyleOption *o, const QSize &size, const QWidget *w) const override
    {
        QSize r = QProxyStyle::sizeFromContents(c, o, size, w);
        switch (c) {
        case CT_PushButton:
            return r + QSize(12, 0);
        case CT_ComboBox:
            return r + QSize(12, 0);
        case CT_CheckBox:
        case CT_RadioButton:
            return r + QSize(2, 0);
        case CT_ItemViewItem: {
            const auto i = qstyleoption_cast<const QStyleOptionViewItem *>(o);
            return i && i->decorationPosition == QStyleOptionViewItem::Left ? r + QSize(8, 6) : r;
        }
        case CT_TabBarTab: {
            const auto tab = qstyleoption_cast<const QStyleOptionTab *>(o);
            const bool side = tab && (tab->shape == QTabBar::RoundedWest || tab->shape == QTabBar::RoundedEast || tab->shape == QTabBar::TriangularWest || tab->shape == QTabBar::TriangularEast);
            return r + (side ? QSize(4, 12) : QSize(20, 4));
        }
        default:
            return r;
        }
    }

private:
    static int comboIcon(const QStyleOptionComboBox *o)
    {
        return o->currentIcon.isNull() ? 0 : o->iconSize.width() + 4;
    }

    // Room on both sides of the text, beyond Breeze's. Some windows have a fixed size made for Breeze: there the text comes first.
    int comboPadding(const QStyleOptionComboBox *o, const QWidget *w) const
    {
        const int room = QProxyStyle::subControlRect(CC_ComboBox, o, SC_ComboBoxEditField, w).width() - comboIcon(o) - 2;
        return qBound(0, (room - o->fontMetrics.horizontalAdvance(o->currentText)) / 2, 6);
    }

    void drawSlider(const QStyleOptionSlider *o, const Tokens &t, const Look &s, QPainter *p, const QWidget *w) const
    {
        const bool horizontal = o->orientation == Qt::Horizontal;
        const QRectF full = subControlRect(CC_Slider, o, SC_SliderGroove, w), handle = subControlRect(CC_Slider, o, SC_SliderHandle, w);
        if (o->subControls & SC_SliderGroove) {
            const QRectF groove = horizontal ? centred(full, full.width(), 16) : centred(full, 16, full.height());
            box(p, groove, 8, s.enabled ? t.tonal() : t.disabled());
            QRectF fill = groove; // from the end that holds the minimum
            if (horizontal)
                o->upsideDown ? fill.setLeft(handle.center().x()) : fill.setRight(handle.center().x());
            else
                o->upsideDown ? fill.setTop(handle.center().y()) : fill.setBottom(handle.center().y());
            QPainterPath clip;
            clip.addRect(fill);
            p->save();
            p->setClipPath(clip, Qt::IntersectClip);
            box(p, groove, 8, s.enabled ? t.primary : t.outlineVariant());
            p->restore();
        }
        const int step = o->tickInterval > 0 ? o->tickInterval : qMax(1, o->pageStep);
        if (o->tickPosition != QSlider::NoTicks && o->subControls & SC_SliderTickmarks && o->maximum > o->minimum) {
            const int length = horizontal ? full.width() : full.height();
            for (qint64 v = o->minimum; v <= o->maximum; v += step) {
                const qreal at = 2.5 + sliderPositionFromValue(o->minimum, o->maximum, int(v), length - 6, o->upsideDown);
                const auto tick = [&](qreal y) {
                    p->fillRect(horizontal ? QRectF(full.x() + at, y, 1, 4) : QRectF(y, full.y() + at, 4, 1), t.outline());
                };
                if (o->tickPosition & QSlider::TicksAbove)
                    tick((horizontal ? full.top() : full.left()) - 6);
                if (o->tickPosition & QSlider::TicksBelow)
                    tick((horizontal ? full.bottom() : full.right()) + 2);
            }
        }
        if (o->subControls & SC_SliderHandle) {
            if (s.focus)
                box(p, handle.adjusted(-3, 0, 3, 0), 6, alpha(t.primary, .26));
            box(p, handle, 3, s.enabled ? t.text : t.outline());
        }
    }
};

class Material3Plugin : public QStylePlugin
{
    Q_OBJECT
    Q_PLUGIN_METADATA(IID QStyleFactoryInterface_iid FILE "union.json")
public:
    QStyle *create(const QString &key) override
    {
        return key.compare(QLatin1String("Union"), Qt::CaseInsensitive) ? nullptr : new Material3Style;
    }
};

#include "style.moc"
