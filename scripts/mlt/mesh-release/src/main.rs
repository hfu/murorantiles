use mlt_core::encoder::{EncoderConfig, Network, Profile, WireVersion};
use mlt_core::geo_types::{Geometry, MultiPoint, Point};
use mlt_core::{Decoder, MValue, MValueScope, Parser, PropKind, PropValue, TileLayer};
use serde::{Deserialize, Serialize};
use std::{env, error::Error, fs, path::Path};

type Result<T> = std::result::Result<T, Box<dyn Error>>;
const TOWER: &str = "bldg_b0ed7abd-582a-429e-9ce4-ef7494211e23";

#[derive(Deserialize)]
struct Tower {
    extent: u32,
    z_step: i8,
    vertices: Vec<[i32; 3]>,
    triangles: Vec<[u32; 3]>,
    part: Vec<u8>,
    uv: Vec<[u32; 2]>,
}

#[derive(Serialize)]
struct Mesh {
    vertices: Vec<[i32; 3]>,
    triangles: Vec<[u32; 3]>,
    part: Vec<u8>,
    uv: Option<Vec<[u32; 2]>>,
}

fn repack(input: &Path, output: &Path, tower: Option<&Tower>, shape_only: bool) -> Result<()> {
    let bytes = fs::read(input)?;
    let mut output_bytes = Vec::new();
    let mut replaced = 0;
    for layer in Parser::default().parse_layers(&bytes)? {
        let source = layer
            .into_tile(&mut Decoder::default())?
            .ok_or("Unknown layer")?;
        let axis = source.z_axis().ok_or("Missing Z axis")?;
        if !source.is_meshes() {
            return Err("Expected mesh geometry".into());
        }
        let extent = source.extent().get();
        let mut builder = TileLayer::builder(source.name(), extent)?;
        builder.set_meshes(axis)?;
        let part = builder.add_scoped_m_value("part", PropKind::U8, MValueScope::Triangle)?;
        let uv = tower
            .filter(|_| !shape_only)
            .map(|_| -> Result<_> {
                Ok((
                    builder.add_m_value("u", PropKind::U32)?,
                    builder.add_m_value("v", PropKind::U32)?,
                ))
            })
            .transpose()?;
        let source_part = source
            .m_value_names()
            .iter()
            .position(|name| name == "part")
            .ok_or("Missing surface roles")?;
        let id = source
            .property_names()
            .iter()
            .position(|name| name == "gml_id");
        for row in source.features() {
            let is_tower = id.is_some_and(
                |i| matches!(&row.properties()[i], PropValue::Str(Some(id)) if id == TOWER),
            );
            if let Some(tower) = tower.filter(|_| is_tower) {
                if (extent, axis.step.exponent()) != (tower.extent, tower.z_step) {
                    return Err("Tower and tile have different coordinate grids".into());
                }
                let points = tower
                    .vertices
                    .iter()
                    .map(|&[x, y, _]| Point::new(x, y))
                    .collect();
                let mut feature = builder.feature(Geometry::MultiPoint(MultiPoint(points)));
                feature.z(tower.vertices.iter().map(|v| v[2]).collect())?;
                feature.triangles(tower.triangles.clone())?;
                feature.m_value(part, MValue::U8(Some(tower.part.clone())))?;
                if let Some((u, v)) = uv {
                    feature.m_value(
                        u,
                        MValue::U32(Some(tower.uv.iter().map(|p| p[0]).collect())),
                    )?;
                    feature.m_value(
                        v,
                        MValue::U32(Some(tower.uv.iter().map(|p| p[1]).collect())),
                    )?;
                }
                feature.finish()?;
                replaced += 1;
            } else {
                let MValue::Str(Some(roles)) = &row.m_values()[source_part] else {
                    return Err("Expected string surface roles".into());
                };
                let mut feature = builder.feature(row.geometry().clone());
                feature.z(row.z().to_vec())?;
                feature.triangles(row.triangles().ok_or("Missing triangles")?.to_vec())?;
                feature.m_value(
                    part,
                    MValue::U8(Some(
                        roles.iter().map(|role| u8::from(role == "roof")).collect(),
                    )),
                )?;
                feature.finish()?;
            }
        }
        let tile = builder.finish();
        let config = EncoderConfig::from_profile(Profile::Web(Network::Cellular4G))
            .with_wire_version(WireVersion::V02);
        output_bytes.extend(tile.encode(config)?);
        if uv.is_some() {
            let meshes = tile
                .features()
                .iter()
                .map(|row| {
                    let Geometry::MultiPoint(points) = row.geometry() else {
                        unreachable!()
                    };
                    let MValue::U8(Some(roles)) = &row.m_values()[0] else {
                        unreachable!()
                    };
                    let uv = match (&row.m_values()[1], &row.m_values()[2]) {
                        (MValue::U32(Some(u)), MValue::U32(Some(v))) => {
                            Some(u.iter().zip(v).map(|(&u, &v)| [u, v]).collect())
                        }
                        _ => None,
                    };
                    Mesh {
                        vertices: points
                            .iter()
                            .zip(row.z())
                            .map(|(p, &z)| [p.x(), p.y(), z])
                            .collect(),
                        triangles: row.triangles().unwrap().to_vec(),
                        part: roles.clone(),
                        uv,
                    }
                })
                .collect::<Vec<_>>();
            fs::write(output.with_extension("json"), serde_json::to_vec(&meshes)?)?;
        }
    }
    if tower.is_some() && replaced != 1 {
        return Err(format!("Expected one tower, replaced {replaced}").into());
    }
    fs::write(output, output_bytes)?;
    Ok(())
}

fn main() -> Result<()> {
    let paths: Vec<_> = env::args_os().skip(1).collect();
    let [input, output, optional @ ..] = paths.as_slice() else {
        return Err("Usage: mesh-release INPUT.mlt OUTPUT.mlt [TOWER.json [--shape-only]]".into());
    };
    let (tower, shape_only) = match optional {
        [] => (None, false),
        [path] => (
            Some(serde_json::from_slice::<Tower>(&fs::read(path)?)?),
            false,
        ),
        [path, flag] if flag == "--shape-only" => (
            Some(serde_json::from_slice::<Tower>(&fs::read(path)?)?),
            true,
        ),
        _ => return Err("Expected at most one tower mesh and --shape-only".into()),
    };
    repack(
        Path::new(input),
        Path::new(output),
        tower.as_ref(),
        shape_only,
    )
}
