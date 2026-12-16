import bpy
from ... import icons
from ...icons import icon_manager
from ... import utils
from bpy.types import Panel
from bl_ui.properties_render import RENDER_PT_context
from bl_ui.properties_render import RenderButtonsPanel


def luxcore_render_draw(panel, context):
    layout = panel.layout
    scene = context.scene

    if scene.render.engine != "LUXCORE":
        return

    config = context.scene.luxcore.config

    # Device
    col_device = layout.column(align=True)
    if config.engine == "PATH":
        col_device.prop(config, "device", text="Compute device", icon="MEMORY")

        if config.device == "OCL":
            gpu_backend = utils.get_addon_preferences(context).gpu_backend

            if gpu_backend == "OPENCL" and not utils.luxutils.is_opencl_build():
                col_device.label(
                    text="No OpenCL support in this BlendLuxCore version",
                    icon=icons.ERROR,
                )
            if gpu_backend == "CUDA" and not utils.luxutils.is_cuda_build():
                col_device.label(
                    text="No CUDA support in this BlendLuxCore version",
                    icon=icons.ERROR,
                )
    else:
        col_device.enabled = False
        col_device.prop(config, "bidir_device", text="Device")

    # Engine
    col = layout.column(align=True)
    col.prop(config, "engine", expand=False, icon="OUTLINER_OB_LIGHT")

    row = layout.row()
    row.operator(
        "luxcore.use_cycles_settings",
        icon_value=icon_manager.get_icon_id("link"),
    )
    row.operator(
        "luxcore.render_settings_helper",
        icon_value=icon_manager.get_icon_id("help"),
    )



class LUXCORE_RENDER_PT_ml_hero(RenderButtonsPanel, Panel):
    COMPAT_ENGINES = {"LUXCORE"}
    bl_label = "ML HERO Spectral"
    bl_order = 15
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        config = context.scene.luxcore.config

        layout.use_property_split = True
        layout.use_property_decorate = False

        layout.prop(config, "ml_hero_enable", text="ML HERO Spectral")

        if config.ml_hero_enable:
            layout.prop(config, "ml_hero_sampling_mode", text="HERO Sampling")
            layout.prop(config, "ml_hero_wavelength_count", text="HERO Wavelengths")
            layout.prop(config, "ml_hero_glass_mode", text="Glass Mode")
            layout.prop(config, "ml_hero_splitting_enable", text="Spectral Wavelength Splitting (Experimental)")
            if config.ml_hero_splitting_enable:
                layout.label(text="15gl preparation only: no extra rays yet", icon="INFO")
            layout.prop(config, "ml_hero_roughglass_fresnel_importance", text="RoughGlass Fresnel Importance (CPU)")
            layout.prop(config, "ml_hero_glass_per_lane_weight", text="Glass Per-Lane Weight")
            layout.prop(config, "ml_hero_quarter_cycling", text="Quarter Phase Cycling")
            layout.prop(config, "ml_hero_matte_basis_compensation", text="Matte Basis Compensation")
            layout.prop(config, "ml_hero_generic_reflectance_compensation", text="Generic Reflectance Compensation (recommended)")
            layout.prop(config, "ml_hero_glossy2_basis_compensation", text="Glossy2 Kd Basis Compensation")
            if config.ml_hero_generic_reflectance_compensation:
                layout.label(text="Generic Reflectance Compensation: recommended HERO color correction", icon="CHECKMARK")
            if config.ml_hero_glossy2_basis_compensation:
                layout.label(text="Glossy2 Kd Basis Compensation: recommended HERO color correction", icon="CHECKMARK")
            if config.ml_hero_matte_basis_compensation:
                layout.label(text="Matte Basis Compensation: Experimental A/B", icon="EXPERIMENTAL")
            layout.prop(config, "ml_hero_dual_termination_compensation", text="Dual-Termination Compensation")
            layout.label(text="Dual-Termination Compensation: BIDIR spectral connections", icon="EXPERIMENTAL")

            if config.ml_hero_glass_mode == "1":
                layout.label(text="Glass Mode: Experimental", icon="INFO")
            layout.label(text="Mode: ML HERO", icon="CHECKMARK")
        else:
            layout.label(text="Mode: LuxCore Standard")


def sms_settings_available(config):
    return (
        config.ml_hero_enable and config.engine == "PATH" and config.device == "CPU"
        and not config.path.hybridbackforward_enable and not config.photongi.enabled
    )


class LUXCORE_RENDER_PT_ml_hero_caustics(RenderButtonsPanel, Panel):
    COMPAT_ENGINES = {"LUXCORE"}
    bl_label = "Caustics"
    bl_parent_id = "LUXCORE_RENDER_PT_ml_hero"

    def draw(self, context):
        layout = self.layout
        config = context.scene.luxcore.config
        layout.use_property_split = True
        layout.use_property_decorate = False

        col = layout.column()
        col.enabled = sms_settings_available(config)
        col.prop(config, "ml_hero_caustics_method")
        method = config.ml_hero_caustics_method
        if method in {"MNEE", "LEGACY"}:
            col.prop(config, "ml_hero_mnee_max_chain", text="MNEE Max Chain Length" if method == "LEGACY" else "Max Chain Length")
        if method == "LEGACY":
            col.prop(config, "ml_hero_sms_start_attempts")


class LUXCORE_RENDER_PT_ml_hero_sms(RenderButtonsPanel, Panel):
    COMPAT_ENGINES = {"LUXCORE"}
    bl_label = "SMS"
    bl_parent_id = "LUXCORE_RENDER_PT_ml_hero_caustics"

    @classmethod
    def poll(cls, context):
        return super().poll(context) and context.scene.luxcore.config.ml_hero_caustics_method == "SMS"

    def draw(self, context):
        config = context.scene.luxcore.config
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        layout.enabled = sms_settings_available(config)
        layout.prop(config, "ml_hero_sms_start_attempts")
        layout.prop(config, "ml_hero_sms_guiding")


class LUXCORE_RENDER_PT_ml_hero_sms_experimental(RenderButtonsPanel, Panel):
    COMPAT_ENGINES = {"LUXCORE"}
    bl_label = "Experimentell"
    bl_options = {"DEFAULT_CLOSED"}
    bl_parent_id = "LUXCORE_RENDER_PT_ml_hero_sms"

    @classmethod
    def poll(cls, context):
        return LUXCORE_RENDER_PT_ml_hero_sms.poll(context)

    def draw(self, context):
        config = context.scene.luxcore.config
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        layout.enabled = sms_settings_available(config)
        layout.prop(config, "ml_hero_sms_glossy_glass_eye")
        layout.prop(config, "ml_hero_sms_sphere_face_fallback")
        layout.prop(config, "ml_hero_sms_long_retry_warmup")


class LUXCORE_RENDER_PT_ml_hero_diagnostics(RenderButtonsPanel, Panel):
    COMPAT_ENGINES = {"LUXCORE"}
    bl_label = "ML HERO Diagnostics"
    bl_order = 16
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        config = context.scene.luxcore.config

        layout.use_property_split = True
        layout.use_property_decorate = False

        layout.prop(config, "ml_hero_diagnostics", text="Enable Diagnostics")

        col = layout.column()
        col.enabled = config.ml_hero_diagnostics
        col.prop(config, "ml_hero_current_diagnostics", text="Current Diagnostics")
        col.prop(config, "ml_hero_legacy_diagnostics", text="Legacy Diagnostics")
        col.prop(config, "ml_hero_heavy_diagnostics", text="Heavy Diagnostics")

        method = config.ml_hero_caustics_method
        available = (
            config.engine == "PATH"
            and config.device == "CPU"
            and config.ml_hero_enable
            and not config.path.hybridbackforward_enable
            and not config.photongi.enabled
        )
        row = layout.row()
        row.enabled = available and method in {"MNEE", "LEGACY"}
        row.prop(config, "ml_hero_mnee_mis")

        probe = layout.column()
        probe.enabled = available and config.ml_hero_diagnostics and method != "OFF"
        if method == "SMS" and config.get("ml_hero_caustics_method") is not None:
            row = layout.row()
            row.enabled = available
            row.prop(config, "ml_hero_sms_isolated_film")
        probe.prop(config, "ml_hero_sms_probe")
        if config.ml_hero_sms_probe:
            probe.prop(config, "ml_hero_sms_chain_length")
            if config.ml_hero_sms_chain_length % 2:
                probe.label(text="Enter an even number of glass interfaces", icon="ERROR")

        info = layout.box()
        info.label(text="Current: lightweight active research checks", icon="INFO")
        info.label(text="Legacy: older diagnostics kept for regression", icon="INFO")
        info.label(text="Heavy: dense 1 nm / multi-trial analysis", icon="INFO")

        if not config.ml_hero_diagnostics:
            layout.label(text="Fast render mode: all diagnostics OFF", icon="CHECKMARK")
        elif config.ml_hero_heavy_diagnostics:
            layout.label(text="Heavy diagnostics ON - render may be much slower", icon="ERROR")
        elif config.ml_hero_current_diagnostics and config.ml_hero_legacy_diagnostics:
            layout.label(text="Current + Legacy diagnostics enabled", icon="INFO")
        elif config.ml_hero_current_diagnostics:
            layout.label(text="Current lightweight diagnostics enabled", icon="INFO")
        elif config.ml_hero_legacy_diagnostics:
            layout.label(text="Legacy diagnostics enabled", icon="INFO")
        else:
            layout.label(text="Master ON, but no diagnostic group selected", icon="INFO")




class LUXCORE_RENDER_PT_lightpaths(RenderButtonsPanel, Panel):
    COMPAT_ENGINES = {"LUXCORE"}
    bl_label = "Light Paths"
    bl_order = 20

    def draw_header(self, context):
        layout = self.layout
        layout.label(text="", icon_value=icon_manager.get_icon_id("logotype"))

    def draw(self, context):
        pass


class LUXCORE_RENDER_PT_lightpaths_bounces(RenderButtonsPanel, Panel):
    COMPAT_ENGINES = {"LUXCORE"}
    bl_parent_id = "LUXCORE_RENDER_PT_lightpaths"
    bl_label = "Max Bounces"

    def draw(self, context):
        layout = self.layout
        config = context.scene.luxcore.config

        layout.use_property_split = True
        layout.use_property_decorate = False

        col = layout.column(align=True)
        if config.engine == "PATH":
            # Path options
            col.prop(config.path, "depth_total")

            def draw_bounce_prop(layout, name):
                row = layout.row(align=True)
                row.alert = (
                    getattr(config.path, name) > config.path.depth_total
                )
                row.prop(config.path, name)

            col = layout.column(align=True)
            draw_bounce_prop(col, "depth_diffuse")
            draw_bounce_prop(col, "depth_glossy")
            draw_bounce_prop(col, "depth_specular")

            col.separator()
            col.prop(config.path, "rr_depth", text="Russian Roulette Start Depth")
            col.prop(config.path, "rr_cap", text="Russian Roulette Survival Limit")
        else:
            # Bidir options
            col.prop(config, "bidir_path_maxdepth")
            col.prop(config, "bidir_light_maxdepth")

            col.separator()
            col.prop(config, "bidir_rr_depth", text="Russian Roulette Start Depth")
            col.prop(config, "bidir_rr_cap", text="Russian Roulette Survival Limit")
        # Camera / Eye Glass RR follows the selected CPU engine. Material RR
        # remains unavailable on the PATH hybrid eye side for now.
        supports_spectral_glass_rr = (
            (config.engine == "BIDIR" and config.bidir_device == "CPU")
            or (config.engine == "PATH" and config.device == "CPU"
                and not config.use_tiles)
        )
        spectral_glass_rr_enabled = (
            supports_spectral_glass_rr
            and config.ml_hero_enable
            and int(config.ml_hero_wavelength_count) > 1
        )
        glass_box = col.box()
        glass_box.label(text="Spectral Glass RR (Experimental)")
        row = glass_box.row()
        row.enabled = spectral_glass_rr_enabled
        row.prop(config, "ml_hero_rr_glass_eta_experiment")

        supports_lighttracing_glass_rr = (
            config.engine == "PATH"
            and config.device == "CPU"
            and not config.use_tiles
            and config.path.hybridbackforward_enable
            and config.ml_hero_enable
            and int(config.ml_hero_wavelength_count) > 1
        )
        row = glass_box.row()
        row.enabled = supports_lighttracing_glass_rr
        row.prop(config, "ml_hero_rr_glass_lighttracing_enable")
        settings = glass_box.column(align=True)
        settings.enabled = (
            supports_lighttracing_glass_rr
            and config.ml_hero_rr_glass_lighttracing_enable
        )
        settings.prop(config, "ml_hero_rr_glass_lighttracing_depth")
        settings.prop(config, "ml_hero_rr_glass_lighttracing_cap")
        if config.path.hybridbackforward_enable and not supports_lighttracing_glass_rr:
            glass_box.label(text="Light-Tracing RR requires CPU PATH and multiple wavelengths", icon="INFO")

        supports_spectral_material_rr = (
            supports_spectral_glass_rr
            and not (config.engine == "PATH" and config.path.hybridbackforward_enable)
        )
        spectral_material_rr_enabled = (
            supports_spectral_material_rr
            and config.ml_hero_enable
            and int(config.ml_hero_wavelength_count) > 1
        )
        row = col.row()
        row.enabled = spectral_material_rr_enabled
        row.prop(config, "ml_hero_rr_material_experiment",
                 text="Spectral Material RR (Experimental)")
        if not supports_spectral_glass_rr and not config.path.hybridbackforward_enable:
            col.label(text="Not available in this engine yet", icon="INFO")



class LUXCORE_RENDER_PT_add_light_tracing(RenderButtonsPanel, Panel):
    COMPAT_ENGINES = {"LUXCORE"}
    bl_label = "Light Tracing"
    bl_parent_id = "LUXCORE_RENDER_PT_lightpaths"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        config = context.scene.luxcore.config
        engine = context.scene.render.engine
        return (
            config.engine == "PATH"
            and not config.use_tiles
            and engine == "LUXCORE"
        )

    def error(self, context):
        use_native_cpu = context.scene.luxcore.devices.use_native_cpu
        config = context.scene.luxcore.config
        return config.device == "OCL" and not use_native_cpu

    def draw_header(self, context):
        layout = self.layout
        config = context.scene.luxcore.config
        layout.prop(config.path, "hybridbackforward_enable", text="")

        if config.path.hybridbackforward_enable and self.error(context):
            layout.label(icon=icons.WARNING)

    def draw(self, context):
        layout = self.layout
        config = context.scene.luxcore.config

        layout.use_property_split = True
        layout.use_property_decorate = False
        layout.enabled = config.path.hybridbackforward_enable

        if config.device == "CPU":
            layout.prop(config.path, "hybridbackforward_lightpartition")
        else:
            layout.prop(config.path, "hybridbackforward_lightpartition_opencl")
        layout.prop(config.path, "hybridbackforward_glossinessthresh")

        row = layout.row()
        row.enabled = config.device == "CPU" and config.ml_hero_enable
        row.prop(config, "ml_hero_mnee_hybrid_audit")

        row = layout.row()
        row.enabled = config.device == "CPU"
        row.prop(config, "ml_hero_hybrid_mis_raw_experiment")
        if config.ml_hero_hybrid_mis_raw_experiment and config.device == "CPU":
            layout.label(text="Experimental A/B: raw BSDF PDF in direct-light MIS", icon="EXPERIMENTAL")

        if self.error(context):
            layout.label(
                text='Enable "Use CPUs" in LuxCore device settings',
                icon=icons.WARNING,
            )

            col = layout.column(align=True)
            col.use_property_split = False
            col.prop(
                context.scene.luxcore.devices,
                "use_native_cpu",
                toggle=True,
                text="Fix this problem",
            )


class LUXCORE_RENDER_PT_lightpaths_clamping(RenderButtonsPanel, Panel):
    COMPAT_ENGINES = {"LUXCORE"}
    bl_parent_id = "LUXCORE_RENDER_PT_lightpaths"
    bl_label = "Clamping"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        layout = self.layout
        config = context.scene.luxcore.config
        layout.prop(config.path, "use_clamping", text="")

    def draw(self, context):
        layout = self.layout
        config = context.scene.luxcore.config

        layout.use_property_split = True
        layout.use_property_decorate = False

        layout.active = config.path.use_clamping
        layout.prop(config.path, "clamping")

        if config.path.suggested_clamping_value == -1:
            # Optimal clamp value not yet found, need to start a render first
            if config.path.use_clamping:
                # Can't compute optimal value if clamping is enabled
                layout.label(
                    text="Render without clamping to get suggested clamp value",
                    icon=icons.INFO,
                )
            else:
                layout.label(
                    text="Start a render to get a suggested clamp value",
                    icon=icons.INFO,
                )
        else:
            # Show a button that can be used to set the optimal clamp value
            op_text = (
                "Set Suggested Value: %f"
                % config.path.suggested_clamping_value
            )
            layout.operator(
                "luxcore.set_suggested_clamping_value", text=op_text
            )


def compatible_panels():
    panels = [
        "RENDER_PT_color_management",
        "RENDER_PT_color_management_curves",
    ]
    types = bpy.types
    return [getattr(types, p) for p in panels if hasattr(types, p)]


def register():
    # We append our draw function to the existing Blender render panel
    RENDER_PT_context.append(luxcore_render_draw)
    for panel in compatible_panels():
        panel.COMPAT_ENGINES.add("LUXCORE")


def unregister():
    RENDER_PT_context.remove(luxcore_render_draw)
    for panel in compatible_panels():
        panel.COMPAT_ENGINES.remove("LUXCORE")
