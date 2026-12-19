import bpy
from ... import icons
from ...icons import icon_manager
from ... import utils
from ...export.config import (
    hero_floor_guiding_problem,
    hero_glass_fresnel_unavailable_reason,
    hero_guiding_method,
    hero_guiding_unavailable_reason,
    hero_openpgl_supported,
)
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
            fresnel_reason = hero_glass_fresnel_unavailable_reason(context.scene)
            fresnel_row = layout.row()
            fresnel_row.enabled = fresnel_reason is None
            fresnel_row.prop(config, "ml_hero_glass_fresnel_importance")
            if fresnel_reason and config.ml_hero_glass_fresnel_importance:
                layout.label(text=fresnel_reason, icon="INFO")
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


class LUXCORE_RENDER_PT_hero_path_guiding(RenderButtonsPanel, Panel):
    COMPAT_ENGINES = {"LUXCORE"}
    bl_label = "HERO Path Guiding (Experimental)"
    bl_order = 16
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        if not super().poll(context):
            return False
        config = context.scene.luxcore.config
        return config.engine == "PATH" and config.device == "CPU" and not config.use_tiles

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        settings = scene.luxcore.config.hero_path_guiding
        reason = hero_guiding_unavailable_reason(scene)
        layout.use_property_split = True
        layout.use_property_decorate = False
        row = layout.row()
        row.enabled = reason is None
        row.prop(settings, "enabled")
        if reason:
            layout.label(text=reason, icon="INFO")

        options = layout.column()
        options.enabled = settings.enabled and reason is None
        method = hero_guiding_method(scene)
        if hero_openpgl_supported():
            choice = options.row()
            choice.enabled = scene.luxcore.config.ml_hero_enable and not settings.floor_only
            choice.prop(settings, "method")
            if settings.enabled and method != settings.method and not settings.floor_only:
                options.label(text="Enable ML HERO Spectral to use the selected method", icon="INFO")
        if options.enabled and settings.floor_only:
            options.label(text="Matte floor only")
        elif options.enabled and method == "OPENPGL":
            options.label(text="OpenPGL trains during rendering")


class LUXCORE_RENDER_PT_hero_path_guiding_floor(RenderButtonsPanel, Panel):
    COMPAT_ENGINES = {"LUXCORE"}
    bl_label = "Advanced Settings"
    bl_parent_id = "LUXCORE_RENDER_PT_hero_path_guiding"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return LUXCORE_RENDER_PT_hero_path_guiding.poll(context)

    def draw(self, context):
        scene = context.scene
        config = scene.luxcore.config
        settings = config.hero_path_guiding
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        options = layout.column()
        options.enabled = settings.enabled and hero_guiding_unavailable_reason(scene) is None
        method = hero_guiding_method(scene)
        options.prop(settings, "floor_only")
        glossy = options.column()
        glossy.enabled = not settings.floor_only
        glossy.prop(settings, "glossy2")
        row = glossy.row()
        row.enabled = settings.glossy2
        row.prop(settings, "glossy2_probability", slider=True)

        if settings.floor_only:
            problem = hero_floor_guiding_problem(scene)
            active = options.enabled and problem is None and settings.training_mode != "CAPTURE"
            options.label(text="Matte floor: BSDF 75% / Guide 25%" if active else "Matte floor: BSDF 100% / Guide 0%")
            if options.enabled and problem:
                options.label(text=problem, icon="INFO")
        else:
            alpha = min(settings.glossy2_probability, 99) if glossy.enabled and options.enabled and settings.glossy2 else 0
            matte_label = "Matte: BSDF 50% / Guide 50%"
            if method == "OPENPGL":
                matte_label = "Matte: BSDF 75% / Guide 25%"
            elif method == "HERO_SPATIAL":
                matte_label = "Matte: Guide share adapts during rendering"
            options.label(text=matte_label if options.enabled else "Matte: BSDF 100% / Guide 0%")
            options.label(text=f"Glossy2: BSDF {100 - alpha:g}% / Guide {alpha:g}%")
            if settings.glossy2_probability > 99 and options.enabled and settings.glossy2:
                options.label(text="1% native BSDF sampling is reserved for full support", icon="INFO")
            if method == "OPENPGL":
                options.label(text="OpenPGL trains during rendering")
            elif method == "HERO_SPATIAL":
                options.label(text="HERO Spatial validates proposals during rendering")
            else:
                options.label(text="Online training: 1 valid observation per cell")

        options.label(text="Without a proposal: BSDF 100% / Guide 0%")

        if not settings.floor_only:
            return
        layout = options
        layout.prop(settings, "floor")
        layout.prop(settings, "emitter")
        layout.prop(settings, "bounds", text="Bounds (X Min, X Max, Y Min, Y Max)")
        layout.prop(settings, "panes")
        training = layout.column()
        training.enabled = config.ml_hero_enable
        training.prop(settings, "training_mode")
        mode = settings.training_mode
        if mode == "CAPTURE":
            training.prop(settings, "capture_path")
        elif mode == "FROZEN":
            training.prop(settings, "frozen_path")
        if mode != "CAPTURE":
            layout.label(text="Guide ready after 8 observations per cell")
        layout.prop(settings, "contributions_path")
        diagnostics = layout.column()
        diagnostics.enabled = bool(settings.contributions_path.strip())
        diagnostics.prop(settings, "trace_pixel")
        diagnostics.prop(settings, "peaks_roi")
        replay = diagnostics.column()
        replay.enabled = mode == "FROZEN" and config.get_sampler() == "RANDOM"
        replay.prop(settings, "replay_threshold")
        replay.prop(settings, "replay_sample")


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
