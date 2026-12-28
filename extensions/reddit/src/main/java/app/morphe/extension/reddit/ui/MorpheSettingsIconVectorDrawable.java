/**
 * Copyright 2026 Morphe.
 * https://github.com/MorpheApp/morphe-patches
 * <p>
 * File-Specific License Notice (GPLv3 Section 7 Terms)
 * <p>
 * This file is part of the Morphe patches project and is licensed under
 * the GNU General Public License version 3 (GPLv3), with the Additional
 * Terms under Section 7 described in the Morphe patches
 * LICENSE file: https://github.com/MorpheApp/morphe-patches/blob/main/NOTICE
 * <p>
 * https://www.gnu.org/licenses/gpl-3.0.html
 * <p>
 * Trademark Notice (GPLv3 Section 7(e)):
 * ----------------------------------------------------
 * This file programmatically renders the Morphe logo.
 * <p>
 * "Morphe" and associated logos are trademarks and copyrighted
 * works owned by Morphe. No rights under trademark law are
 * granted by this license.
 * <p>
 * Distribution or modification of this file does not grant
 * permission to use the Morphe name, logo, or branding in a
 * manner that implies endorsement, affiliation, or official status.
 * <p>
 * For official branding assets and usage guidelines, see:
 * https://github.com/MorpheApp/morphe-branding
 * <p>
 * Distribution and Derivative Works:
 * ----------------------------------
 * This comment block MUST be preserved in all copies, distributions,
 * and derivative works of this file, whether in source or modified
 * form.
 * <p>
 * All other terms of the Morphe Patches LICENSE, including Section 7c
 * (Project Name Restriction) and the GPLv3 itself, remain fully
 * applicable to this file.
 */

package app.morphe.extension.reddit.ui;

import static androidx.core.graphics.PathParser.createPathFromPathData;

import android.content.res.Resources;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.LayerDrawable;
import android.graphics.drawable.ShapeDrawable;
import android.graphics.drawable.shapes.PathShape;

@SuppressWarnings("unused")
public class MorpheSettingsIconVectorDrawable {
    private static final Path PATH_START =
            createPathFromPathData("M19.8,8.2 A8.4,8.4 0 1,0 19.8,15.8 L19.8,12.6 L13.4,12.6"); // G Tube: G letter icon;
    private static final Path PATH_END =
            createPathFromPathData("M0,0"); // G Tube: single-path G, no second stroke;
    private static final int INTRINSIC_SIZE_PX = (int) (100 * Resources.getSystem().getDisplayMetrics().density);
    private static final float VIEW_PORT_SIZE = 24f; // viewportWidth, viewportHeight

    public static Drawable getIcon() {
        Drawable[] layers = {getShapeDrawable(PATH_START), getShapeDrawable(PATH_END)};
        return new LayerDrawable(layers);
    }

    private static ShapeDrawable getShapeDrawable(Path path) {
        PathShape pathShape = new PathShape(path, VIEW_PORT_SIZE, VIEW_PORT_SIZE);
        ShapeDrawable strokeDrawable = new ShapeDrawable(pathShape);
        Paint strokePaint = strokeDrawable.getPaint();
        strokePaint.setColor(Color.BLACK);
        strokePaint.setStyle(Paint.Style.STROKE);
        strokePaint.setStrokeWidth(1.8f);
        strokePaint.setStrokeJoin(Paint.Join.ROUND);
        strokePaint.setStrokeCap(Paint.Cap.ROUND);
        strokePaint.setAntiAlias(true);
        strokeDrawable.setIntrinsicWidth(INTRINSIC_SIZE_PX);
        strokeDrawable.setIntrinsicHeight(INTRINSIC_SIZE_PX);

        return strokeDrawable;
    }
}
