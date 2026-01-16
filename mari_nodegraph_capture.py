"""
Mari Node Graph Capture - High-resolution screenshot tool for Mari's node graph.
Adapted from Nuke's DAG Capture implementation.

Captures the Node Graph by tiling: zoom to grid positions, screenshot each tile,
stitch them together into a high-resolution PNG.

Made by John Chedeville, January 2026
https://jchd.me
"""

import mari
from PySide2 import QtWidgets, QtGui, QtCore
from math import ceil
import time


def find_nodegraph_widget():
    """
    Find the Qt widget that renders the Node Graph.

    Strategy: Find the Node Graph dock widget, then get its QGraphicsView child.
    This ensures we capture the actual Node Graph and not other widgets like Image Manager.
    """
    app = QtWidgets.QApplication.instance()
    all_widgets = app.allWidgets()

    # Find the Node Graph dock widget
    node_graph_dock = None
    for widget in all_widgets:
        if isinstance(widget, QtWidgets.QDockWidget):
            title = widget.windowTitle()
            if 'node' in title.lower() and 'graph' in title.lower():
                node_graph_dock = widget
                break

    if not node_graph_dock:
        raise RuntimeError("Node Graph dock widget not found")

    print(f"Found Node Graph dock: '{node_graph_dock.windowTitle()}'")

    # Search for QGraphicsView inside the dock widget
    # Use recursive search through children
    def find_graphics_view(parent, max_depth=10):
        """Recursively search for QGraphicsView in widget hierarchy."""
        def recurse(widget, depth):
            if depth > max_depth:
                return None

            # Check if this widget is a QGraphicsView
            if isinstance(widget, QtWidgets.QGraphicsView):
                # Make sure it's visible and reasonably sized
                if widget.isVisible() and widget.width() > 200 and widget.height() > 150:
                    return widget

            # Search children
            for child in widget.children():
                if isinstance(child, QtWidgets.QWidget):
                    result = recurse(child, depth + 1)
                    if result:
                        return result

            return None

        return recurse(parent, 0)

    graphics_view = find_graphics_view(node_graph_dock)

    if not graphics_view:
        raise RuntimeError("QGraphicsView not found in Node Graph dock widget")

    print(f"Selected Node Graph widget: QGraphicsView [{graphics_view.width()}x{graphics_view.height()}]")
    return graphics_view


def get_nodegraph_view():
    """Get Mari's NodeGraphView wrapper API."""
    node_graph_palette = next((p for p in mari.palettes.list() if p.name() == "Node Graph"), None)
    if not node_graph_palette:
        raise RuntimeError("Node Graph palette not found")

    view_list = node_graph_palette.nodeGraphViewList()
    if not view_list:
        raise RuntimeError("No Node Graph views available")

    return view_list[0]


def get_view_bbox(graphics_view, mari_view):
    """
    Calculate bounding box to capture based on the actual visible viewport.

    Uses QGraphicsView's mapToScene to get accurate scene coordinates.

    Returns: (min_x, min_y, max_x, max_y)
    """
    # Get viewport rectangle in widget coordinates
    viewport_rect = graphics_view.viewport().rect()

    # Map viewport corners to scene coordinates
    top_left = graphics_view.mapToScene(viewport_rect.topLeft())
    bottom_right = graphics_view.mapToScene(viewport_rect.bottomRight())

    min_x = min(top_left.x(), bottom_right.x())
    max_x = max(top_left.x(), bottom_right.x())
    min_y = min(top_left.y(), bottom_right.y())
    max_y = max(top_left.y(), bottom_right.y())

    center = mari_view.center()
    zoom = mari_view.zoomLevel()

    print(f"Using actual viewport bbox: center=({center.x():.1f}, {center.y():.1f}), zoom={zoom:.2f}")
    print(f"  Visible area: {max_x - min_x:.1f} x {max_y - min_y:.1f} scene units")

    return (min_x, min_y, max_x, max_y)


def estimate_navigator_size(widget_width, widget_height):
    """
    Estimate the navigator map size based on viewport dimensions.

    The navigator appears to be roughly proportional to the viewport.
    Returns estimated width to crop from the right side.
    """
    # The navigator is roughly 40% of the smaller dimension
    # This is a heuristic based on observation
    min_dimension = min(widget_width, widget_height)
    navigator_estimate = int(min_dimension * 0.40)  # 40% of smaller dimension

    # Add safety margin of 80px
    return navigator_estimate + 80


def capture_nodegraph_tiled(output_path, zoom=1.0, margins=0, crop_right=-1,
                            tile_delay=0.05, deselect_before=True, tile_overlap=2):
    """
    Capture Node Graph by tiling and stitching screenshots.

    Captures the current viewport area - frame your nodes before running!

    Args:
        output_path: Path to save PNG file
        zoom: Zoom level (1.0 = 100%)
        margins: Margin pixels around current viewport
        crop_right: Pixels to crop from right (for navigator map). Use -1 for auto-detect.
        tile_delay: Delay in seconds between tiles (for viewport refresh)
        deselect_before: Deselect nodes before capture for cleaner output
        tile_overlap: Pixel overlap between tiles to avoid grid lines (default 2px)

    Returns:
        True if successful, False otherwise
    """
    try:
        print("\n" + "="*60)
        print("Mari Node Graph Capture")
        print("="*60)

        # Get Mari's Node Graph API
        mari_view = get_nodegraph_view()
        node_graph = mari_view.nodeGraph()

        # Save original state
        orig_center = mari_view.center()
        orig_zoom = mari_view.zoomLevel()

        # Frame all nodes before capturing
        print("Fitting all nodes to viewport...")
        try:
            # Try to frame all nodes (this will zoom to fit all nodes in view)
            mari_view.frameAll()
            QtWidgets.QApplication.processEvents()
            time.sleep(0.1)  # Give it time to update
        except AttributeError:
            # If frameAll doesn't exist, try frame() or frameSelection()
            try:
                if hasattr(mari_view, 'frame'):
                    mari_view.frame()
                elif hasattr(mari_view, 'frameSelection'):
                    # Frame selection won't work well, so skip
                    print("  Warning: frameAll() not available, using current view")
            except:
                print("  Warning: Could not auto-fit nodes, using current view")

        # Handle selection
        selected_nodes = []
        if deselect_before and node_graph:
            if hasattr(node_graph, 'selectedNodeList'):
                selected_nodes = node_graph.selectedNodeList()
                for node in selected_nodes:
                    node.setSelected(False)

        # Find the rendering widget
        dag_widget = find_nodegraph_widget()
        widget_width = dag_widget.width()
        widget_height = dag_widget.height()

        # Auto-detect navigator crop if needed
        if crop_right == -1:
            crop_right = estimate_navigator_size(widget_width, widget_height)

        # Calculate bounding box
        bbox = get_view_bbox(dag_widget, mari_view)

        # Add margins
        margin_in_scene = int(margins / zoom)
        min_x = bbox[0] - margin_in_scene
        min_y = bbox[1] - margin_in_scene
        max_x = bbox[2] + margin_in_scene
        max_y = bbox[3] + margin_in_scene

        # Calculate capture dimensions
        capture_width = widget_width - crop_right
        capture_height = widget_height

        if capture_width <= 0:
            raise ValueError("crop_right is larger than widget width!")

        # Calculate final image dimensions
        img_width = int((max_x - min_x) * zoom)
        img_height = int((max_y - min_y) * zoom)

        # Calculate tiles (account for overlap to prevent grid lines)
        effective_tile_width = capture_width - tile_overlap
        effective_tile_height = capture_height - tile_overlap
        horizontal_tiles = ceil(img_width / effective_tile_width)
        vertical_tiles = ceil(img_height / effective_tile_height)
        total_tiles = horizontal_tiles * vertical_tiles

        print(f"Output: {img_width}x{img_height}px | Tiles: {horizontal_tiles}x{vertical_tiles} ({total_tiles})")
        print(f"Capturing...")

        # Create output image
        final_pixmap = QtGui.QPixmap(img_width, img_height)
        painter = QtGui.QPainter(final_pixmap)
        painter.setCompositionMode(QtGui.QPainter.CompositionMode_SourceOver)

        # Capture tiles
        tile_count = 0

        for tile_x in range(horizontal_tiles):
            # Calculate X center for this column (using effective tile width for overlap)
            x_offset_tile = min_x + (effective_tile_width / zoom) * tile_x
            x_offset_zoom = (capture_width + crop_right) / zoom / 2
            center_x = x_offset_tile + x_offset_zoom

            for tile_y in range(vertical_tiles):
                tile_count += 1

                # Calculate Y center for this tile (using effective tile height for overlap)
                y_offset_tile = min_y + (effective_tile_height / zoom) * tile_y
                y_offset_zoom = capture_height / zoom / 2
                center_y = y_offset_tile + y_offset_zoom

                # Set zoom and center (Mari API)
                mari_view.setZoomLevel(zoom)
                mari_view.setCenter(QtCore.QPointF(center_x, center_y))

                # Wait for viewport refresh
                QtWidgets.QApplication.processEvents()
                time.sleep(tile_delay)
                QtWidgets.QApplication.processEvents()

                # Capture this tile
                tile_pixmap = dag_widget.grab()

                if tile_pixmap.isNull():
                    print(f"  Warning: Tile {tile_count} failed")
                    continue

                # Calculate paste position in final image (with overlap)
                paste_x = effective_tile_width * tile_x
                paste_y = effective_tile_height * tile_y

                # Crop the tile to remove borders (crop tile_overlap/2 from each edge)
                crop_amount = tile_overlap // 2
                if crop_amount > 0:
                    # Crop borders from the tile
                    cropped_rect = QtCore.QRect(
                        crop_amount, crop_amount,
                        tile_pixmap.width() - crop_amount * 2,
                        tile_pixmap.height() - crop_amount * 2
                    )
                    tile_pixmap = tile_pixmap.copy(cropped_rect)

                # Draw tile to final image
                painter.drawPixmap(paste_x, paste_y, tile_pixmap)

                # Progress indicator
                if tile_count % 10 == 0 or tile_count == total_tiles:
                    print(f"  Progress: {tile_count}/{total_tiles}")

        # Finish painting
        painter.end()

        # Restore original state
        mari_view.setZoomLevel(orig_zoom)
        mari_view.setCenter(orig_center)

        # Restore selection
        for node in selected_nodes:
            node.setSelected(True)

        # Save final image
        success = final_pixmap.save(output_path)

        if success:
            print(f"Saved: {output_path}")
            print("="*60)
        else:
            print(f"Error: Failed to save image")
            print("="*60)

        return success

    except Exception as e:
        import traceback
        print(f"\nError: {e}")
        print(traceback.format_exc())
        print("="*60)
        return False


def get_default_output_path():
    """Get default output path (Downloads folder or script location)."""
    import os

    # Try Downloads folder first
    downloads = os.path.join(os.path.expanduser("~"), "Downloads")
    if os.path.exists(downloads):
        return os.path.join(downloads, "node_graph_capture.png")

    # Fallback to current directory
    return os.path.join(os.getcwd(), "node_graph_capture.png")


def open_capture_dialog():
    """Open a simple dialog to configure and run the capture."""

    # Check if project is loaded
    if not mari.projects.current():
        QtWidgets.QMessageBox.warning(
            QtWidgets.QApplication.activeWindow(),
            "No Project Loaded",
            "Please load a project with nodes before capturing the Node Graph."
        )
        return

    class CaptureDialog(QtWidgets.QDialog):
        def __init__(self):
            super().__init__(QtWidgets.QApplication.activeWindow())
            self.setWindowTitle("Node Graph Screenshot")
            self.setMinimumWidth(400)

            # Load settings
            self.settings = QtCore.QSettings("MariTools", "NodeGraphCapture")

            self._build_ui()
            self._load_settings()

            # Initial estimation update
            self._update_estimation()

        def _build_ui(self):
            layout = QtWidgets.QFormLayout(self)

            # File path
            path_layout = QtWidgets.QHBoxLayout()
            self.path_edit = QtWidgets.QLineEdit()
            self.path_edit.setText(get_default_output_path())
            path_layout.addWidget(self.path_edit)

            browse_btn = QtWidgets.QPushButton("...")
            browse_btn.setFixedWidth(30)
            browse_btn.clicked.connect(self._browse)
            path_layout.addWidget(browse_btn)
            layout.addRow("Output File:", path_layout)

            # Zoom
            self.zoom_spin = QtWidgets.QDoubleSpinBox()
            self.zoom_spin.setRange(0.1, 5.0)
            self.zoom_spin.setValue(1.0)
            self.zoom_spin.setSingleStep(0.25)
            layout.addRow("Zoom:", self.zoom_spin)

            # Margins
            self.margins_spin = QtWidgets.QSpinBox()
            self.margins_spin.setRange(0, 500)
            self.margins_spin.setValue(0)
            self.margins_spin.setSuffix(" px")
            layout.addRow("Margins:", self.margins_spin)

            # Crop right (navigator map)
            crop_layout = QtWidgets.QHBoxLayout()
            self.crop_spin = QtWidgets.QSpinBox()
            self.crop_spin.setRange(-1, 800)
            self.crop_spin.setValue(-1)
            self.crop_spin.setSuffix(" px")
            self.crop_spin.setSpecialValueText("Auto-detect")
            self.crop_spin.setToolTip("Crop pixels from right side for navigator map. -1 = auto-detect, 0 = disable")
            crop_layout.addWidget(self.crop_spin)
            layout.addRow("Crop Right:", crop_layout)

            # Tile delay
            self.delay_spin = QtWidgets.QDoubleSpinBox()
            self.delay_spin.setRange(0, 2)
            self.delay_spin.setValue(0.05)
            self.delay_spin.setSingleStep(0.05)
            self.delay_spin.setSuffix(" s")
            self.delay_spin.setToolTip("Delay between tiles for viewport refresh")
            layout.addRow("Tile Delay:", self.delay_spin)

            # Tile overlap
            self.overlap_spin = QtWidgets.QSpinBox()
            self.overlap_spin.setRange(0, 10)
            self.overlap_spin.setValue(2)
            self.overlap_spin.setSuffix(" px")
            self.overlap_spin.setToolTip("Pixel overlap between tiles to prevent grid lines")
            layout.addRow("Tile Overlap:", self.overlap_spin)

            # Deselect option
            self.deselect_check = QtWidgets.QCheckBox("Deselect nodes before capture")
            self.deselect_check.setChecked(True)
            layout.addRow("", self.deselect_check)

            # Info panel (styled like Nuke)
            self.info_label = QtWidgets.QLabel()
            info_frame = QtWidgets.QFrame()
            info_frame.setFrameStyle(QtWidgets.QFrame.StyledPanel)
            info_layout = QtWidgets.QVBoxLayout(info_frame)
            info_layout.addWidget(self.info_label)
            layout.addRow(info_frame)

            # Buttons
            button_box = QtWidgets.QDialogButtonBox(
                QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel
            )
            button_box.accepted.connect(self._capture)
            button_box.rejected.connect(self.reject)
            layout.addRow(button_box)

            # Connect spinboxes to update estimation
            self.zoom_spin.valueChanged.connect(self._update_estimation)
            self.margins_spin.valueChanged.connect(self._update_estimation)
            self.crop_spin.valueChanged.connect(self._update_estimation)
            self.overlap_spin.valueChanged.connect(self._update_estimation)

        def _browse(self):
            path, _ = QtWidgets.QFileDialog.getSaveFileName(
                self, "Save Node Graph Capture", "", "PNG Images (*.png)"
            )
            if path:
                self.path_edit.setText(path)

        def _update_estimation(self):
            """Update the info label with calculated output size and tile count."""
            try:
                # Get current settings
                zoom = self.zoom_spin.value()
                margins = self.margins_spin.value()
                crop_right = self.crop_spin.value()
                tile_overlap = self.overlap_spin.value()

                # Get Node Graph widget
                mari_view = get_nodegraph_view()
                dag_widget = find_nodegraph_widget()
                widget_width = dag_widget.width()
                widget_height = dag_widget.height()

                # Auto-detect crop if needed
                if crop_right == -1:
                    crop_right = estimate_navigator_size(widget_width, widget_height)

                # Calculate bounding box (use current viewport)
                bbox = get_view_bbox(dag_widget, mari_view)

                # Add margins
                margin_in_scene = int(margins / zoom)
                min_x = bbox[0] - margin_in_scene
                min_y = bbox[1] - margin_in_scene
                max_x = bbox[2] + margin_in_scene
                max_y = bbox[3] + margin_in_scene

                # Calculate capture dimensions
                capture_width = widget_width - crop_right
                capture_height = widget_height

                if capture_width <= 0:
                    self.info_label.setText("Error: Crop > DAG width")
                    return

                # Calculate final image dimensions
                img_width = int((max_x - min_x) * zoom)
                img_height = int((max_y - min_y) * zoom)

                # Calculate tiles
                effective_tile_width = capture_width - tile_overlap
                effective_tile_height = capture_height - tile_overlap
                horizontal_tiles = ceil(img_width / effective_tile_width)
                vertical_tiles = ceil(img_height / effective_tile_height)
                total_tiles = horizontal_tiles * vertical_tiles

                # Update label (clean, minimal format like Nuke)
                self.info_label.setText(f"Output: {img_width} × {img_height} px\nTiles: {total_tiles}")

            except Exception as e:
                self.info_label.setText(f"Error: {str(e)}")

        def _load_settings(self):
            """Load saved settings from QSettings."""
            # Load output path if previously saved
            saved_path = self.settings.value("output_path", "")
            if saved_path:
                self.path_edit.setText(saved_path)

            self.zoom_spin.setValue(self.settings.value("zoom", 1.0, type=float))
            self.margins_spin.setValue(self.settings.value("margins", 0, type=int))
            self.crop_spin.setValue(self.settings.value("crop_right", -1, type=int))
            self.delay_spin.setValue(self.settings.value("tile_delay", 0.05, type=float))
            self.overlap_spin.setValue(self.settings.value("tile_overlap", 2, type=int))
            self.deselect_check.setChecked(self.settings.value("deselect", True, type=bool))

        def _save_settings(self):
            """Save settings to QSettings."""
            self.settings.setValue("output_path", self.path_edit.text())
            self.settings.setValue("zoom", self.zoom_spin.value())
            self.settings.setValue("margins", self.margins_spin.value())
            self.settings.setValue("crop_right", self.crop_spin.value())
            self.settings.setValue("tile_delay", self.delay_spin.value())
            self.settings.setValue("tile_overlap", self.overlap_spin.value())
            self.settings.setValue("deselect", self.deselect_check.isChecked())

        def _capture(self):
            output_path = self.path_edit.text()
            if not output_path:
                QtWidgets.QMessageBox.warning(self, "Error", "Please specify output file path")
                return

            # Save settings before capture
            self._save_settings()

            self.hide()

            success = capture_nodegraph_tiled(
                output_path=output_path,
                zoom=self.zoom_spin.value(),
                margins=self.margins_spin.value(),
                crop_right=self.crop_spin.value(),
                tile_delay=self.delay_spin.value(),
                deselect_before=self.deselect_check.isChecked(),
                tile_overlap=self.overlap_spin.value()
            )

            if success:
                QtWidgets.QMessageBox.information(
                    self, "Success", f"Node Graph saved to:\n{output_path}"
                )
            else:
                QtWidgets.QMessageBox.critical(
                    self, "Error", "Failed to capture Node Graph. Check console for details."
                )

            self.accept()

    dialog = CaptureDialog()
    dialog.exec_()


# Mari menu registration
def register_menu():
    """Register the script in Mari's menu bar."""
    try:
        # Create action with string-based callback (Mari requirement)
        # Note: Mari's action system requires Python code as a string
        action = mari.actions.create(
            'Screenshot',
            'import mari_nodegraph_capture; mari_nodegraph_capture.open_capture_dialog()'
        )

        # Add action to Scripts menu as a top-level item
        mari.menus.addAction(action, "MainWindow/Scripts")

        print("Mari Node Graph Capture: 'Screenshot' menu registered successfully")

    except Exception as e:
        print(f"Mari Node Graph Capture: Failed to register menu - {e}")
        import traceback
        traceback.print_exc()


# Always register the menu when script loads
register_menu()
